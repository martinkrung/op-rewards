import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).parent


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def ts_human(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def with_human_dates(campaign: dict, start_ts: int, end_ts: int) -> dict:
    """Rebuild dict inserting _human fields immediately after each timestamp key."""
    result = {}
    for key, val in campaign.items():
        result[key] = val
        if key == "startTimestamp":
            result["startTimestamp_human"] = ts_human(start_ts)
        elif key == "endTimestamp":
            result["endTimestamp_human"] = ts_human(end_ts)
    return result


def to_wei(s: str, decimals: int) -> str:
    # Use Decimal to avoid float precision issues with values like "8,608.3"
    return str(int(Decimal(s.replace(",", "")) * 10**decimals))


def parse_csv(path: Path) -> tuple[int, int, list[list[str]]]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    # Find the data header row: col 0 is "Epoch" AND the row contains "OP" columns
    # (skips the metadata row "Epoch, 7, days, ..." which also has col 0 == "Epoch")
    header_idx = next(
        (
            i for i, row in enumerate(rows)
            if row and row[0].strip() == "Epoch" and "OP" in [h.strip() for h in row]
        ),
        None,
    )
    if header_idx is None:
        raise ValueError(f"No data header row found (Epoch + OP columns): {path.name}")

    header = rows[header_idx]

    # Locate the two "OP" columns (supply side first, borrow side second)
    op_cols = [i for i, h in enumerate(header) if h.strip() == "OP"]
    if len(op_cols) < 2:
        raise ValueError(
            f"Expected ≥2 'OP' columns in header, found {len(op_cols)}: {path.name}"
        )
    supply_op_col = op_cols[0]
    borrow_op_col = op_cols[1]

    # Collect epoch data rows (col 0 starts with a digit), take first epoch_count rows
    epoch_rows: list[list[str]] = []
    for row in rows[header_idx + 1 :]:
        if row and re.match(r"^\d", row[0].strip()):
            epoch_rows.append(row)

    return supply_op_col, borrow_op_col, epoch_rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Test mode: 12h epochs, amounts ÷ 100")
    args = parser.parse_args()

    config = load_json(ROOT / "config.json")
    epoch_start    = config.pop("epochStart")
    config.pop("epochStart_human", None)   # human-readable comment, not written to output
    epoch_duration = config.pop("epochDuration")
    epoch_count    = config.pop("epochCount")
    token_decimals = config.pop("rewardTokenDecimals")
    # anything left in config (e.g. creator) is merged into every campaign output

    if args.test:
        epoch_hours    = 8
        epoch_duration = epoch_hours * 3600
        epoch_count    = 1
        epoch_start    = 1781697600
        test_op_amount = Decimal("7") * epoch_hours   # 7 OP/h × 8h = 56 OP flat per campaign
        output_dir = ROOT / "output_test"
        print(
            f"*** TEST MODE: {epoch_hours}h epoch × 1, start {ts_human(epoch_start)}, "
            f"amount {test_op_amount} OP per campaign ***"
        )
        # wipe stale files from previous test runs
        if output_dir.exists():
            for f in output_dir.glob("*.json"):
                f.unlink()
    else:
        output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)

    all_csv_files = sorted((ROOT / "csv").glob("*.csv"))
    if not all_csv_files:
        print("No CSV files found in csv/", file=sys.stderr)
        sys.exit(1)

    # In test mode: single fixed market (WBTC_USDC) using its CSV for row iteration
    if args.test:
        wbtc_csv = next(p for p in all_csv_files if "WBTC_USDC" in p.name)
        csv_files = [(wbtc_csv, "WBTC_USDC")]
    else:
        csv_files = []
        for csv_path in all_csv_files:
            m = re.search(r"- (.+?) Lending Market\.csv", csv_path.name)
            if not m:
                print(f"Skipping {csv_path.name}: cannot extract market name", file=sys.stderr)
                continue
            csv_files.append((csv_path, m.group(1)))

    MERKL_MIN_BORROW_OP = Decimal("1176")  # Merkl weekly minimum per campaign
    SPLIT = 3  # epoch groups: 1-SPLIT and SPLIT+1-end

    total_written = 0
    report_rows: list[dict] = []
    epochs_data: dict[str, dict[str, list[Decimal]]] = {}  # [market][side] = [amt_ep1, ...]
    all_campaigns: dict[str, dict[str, list]] = {}  # kept for post-processing

    for csv_path, market in csv_files:
        print(f"Processing {market} ...")

        supply_tpl_path = ROOT / "templates" / f"supply_template_{market}.json"
        borrow_tpl_path = ROOT / "templates" / f"borrow_template_{market}.json"
        missing = [p for p in (supply_tpl_path, borrow_tpl_path) if not p.exists()]
        if missing:
            for p in missing:
                print(f"  ERROR: missing template {p.relative_to(ROOT)}", file=sys.stderr)
            sys.exit(1)

        supply_tpl = load_json(supply_tpl_path)
        borrow_tpl = load_json(borrow_tpl_path)
        market_url = (
            f"https://www.curve.finance/lend/optimism/markets/{borrow_tpl['controller']}"
            if "controller" in borrow_tpl else None
        )

        supply_op_col, borrow_op_col, epoch_rows = parse_csv(csv_path)

        if not args.test and len(epoch_rows) != epoch_count:
            print(
                f"  WARNING: expected {epoch_count} epoch rows, found {len(epoch_rows)}",
                file=sys.stderr,
            )

        combined: dict[str, list] = {"supply": [], "borrow": []}
        op_totals: dict[str, Decimal] = {"supply": Decimal(0), "borrow": Decimal(0)}
        epochs_data[market] = {"supply": [], "borrow": []}

        for i, row in enumerate(epoch_rows[:epoch_count]):
            start_ts = epoch_start + i * epoch_duration
            end_ts   = epoch_start + (i + 1) * epoch_duration

            for side, template, op_col in [
                ("supply", supply_tpl, supply_op_col),
                ("borrow", borrow_tpl, borrow_op_col),
            ]:
                campaign = dict(template)
                if args.test:
                    # template wins — only add config keys absent from template
                    for k, v in config.items():
                        if k not in campaign:
                            campaign[k] = v
                else:
                    campaign.update(config)
                campaign["startTimestamp"] = start_ts
                campaign["endTimestamp"]   = end_ts
                if args.test:
                    campaign["amount"] = str(int(test_op_amount * 10**token_decimals))
                else:
                    campaign["amount"] = str(int(
                        Decimal(row[op_col].replace(",", "")) * 10**token_decimals
                    ))
                if market_url:
                    campaign["url"] = market_url
                campaign = with_human_dates(campaign, start_ts, end_ts)

                out_path = output_dir / f"{market}_{side}_epoch{i + 1}.json"
                with open(out_path, "w") as f:
                    json.dump(campaign, f, indent=2)
                    f.write("\n")

                amount_op = Decimal(campaign["amount"]) / 10**token_decimals
                combined[side].append(campaign)
                op_totals[side] += amount_op
                epochs_data[market][side].append(amount_op)
                total_written += 1

        all_campaigns[market] = combined
        for side, campaigns in combined.items():
            for suffix, subset in [
                ("", campaigns),
                (f"_epoch1-{SPLIT}", campaigns[:SPLIT]),
                (f"_epoch{SPLIT + 1}-{epoch_count}", campaigns[SPLIT:]),
            ]:
                out_path = output_dir / f"{market}_{side}{suffix}.json"
                with open(out_path, "w") as f:
                    json.dump(subset, f, indent=2)
                    f.write("\n")

        report_rows.append({
            "market": market,
            "supply": op_totals["supply"],
            "borrow": op_totals["borrow"],
        })
        print(f"  {epoch_count * 2} epoch files + 6 combined files written")

    # --- Merkl minimum floor: wstETH_WETH borrow ≥ MERKL_MIN_BORROW_OP per epoch ---
    # Any shortfall is transferred from WBTC_USDC borrow so total OP stays constant.
    adjustments: list[dict] = []
    if not args.test and "wstETH_WETH" in all_campaigns and "WBTC_USDC" in all_campaigns:
        ww_borrow   = all_campaigns["wstETH_WETH"]["borrow"]
        wbtc_borrow = all_campaigns["WBTC_USDC"]["borrow"]
        min_wei = int(MERKL_MIN_BORROW_OP * 10**token_decimals)

        for i in range(len(ww_borrow)):
            original_wei = int(ww_borrow[i]["amount"])
            if original_wei < min_wei:
                original_op = Decimal(original_wei) / 10**token_decimals
                delta_op    = MERKL_MIN_BORROW_OP - original_op
                delta_wei   = min_wei - original_wei
                ww_borrow[i]["amount"]   = str(min_wei)
                wbtc_borrow[i]["amount"] = str(int(wbtc_borrow[i]["amount"]) - delta_wei)
                epochs_data["wstETH_WETH"]["borrow"][i]  = MERKL_MIN_BORROW_OP
                epochs_data["WBTC_USDC"]["borrow"][i]   -= delta_op
                adjustments.append({"epoch": i + 1, "original_op": original_op, "delta_op": delta_op})

        if adjustments:
            total_delta = sum(a["delta_op"] for a in adjustments)
            for r in report_rows:
                if r["market"] == "wstETH_WETH":
                    r["borrow"] += total_delta
                elif r["market"] == "WBTC_USDC":
                    r["borrow"] -= total_delta
            for mkt, borrow_camps in [("wstETH_WETH", ww_borrow), ("WBTC_USDC", wbtc_borrow)]:
                for i, camp in enumerate(borrow_camps):
                    out_path = output_dir / f"{mkt}_borrow_epoch{i + 1}.json"
                    with open(out_path, "w") as f:
                        json.dump(camp, f, indent=2)
                        f.write("\n")
                for suffix, subset in [
                    ("", borrow_camps),
                    (f"_epoch1-{SPLIT}", borrow_camps[:SPLIT]),
                    (f"_epoch{SPLIT + 1}-{epoch_count}", borrow_camps[SPLIT:]),
                ]:
                    out_path = output_dir / f"{mkt}_borrow{suffix}.json"
                    with open(out_path, "w") as f:
                        json.dump(subset, f, indent=2)
                        f.write("\n")
            print(f"\nMerkl minimum floor ({MERKL_MIN_BORROW_OP} OP/epoch) applied to wstETH_WETH borrow:")
            for a in adjustments:
                print(f"  Epoch {a['epoch']:2d}: {a['original_op']:>10,.2f} → {MERKL_MIN_BORROW_OP} OP  (WBTC_USDC borrow −{a['delta_op']:,.2f})")

    # --- WBTC_USDC 80/20 supply/borrow rebalance (epochs 2-8 only; epoch 1 already paid) ---
    rebalance_log: list[dict] = []
    if not args.test and "WBTC_USDC" in all_campaigns:
        wbtc_supply = all_campaigns["WBTC_USDC"]["supply"]
        wbtc_borrow = all_campaigns["WBTC_USDC"]["borrow"]
        for i in range(1, len(wbtc_supply)):
            s_wei = int(wbtc_supply[i]["amount"])
            b_wei = int(wbtc_borrow[i]["amount"])
            total_wei = s_wei + b_wei
            new_s_wei = int(Decimal(total_wei) * Decimal("0.80"))
            new_b_wei = total_wei - new_s_wei
            wbtc_supply[i]["amount"] = str(new_s_wei)
            wbtc_borrow[i]["amount"] = str(new_b_wei)
            old_s_op = Decimal(s_wei) / 10**token_decimals
            old_b_op = Decimal(b_wei) / 10**token_decimals
            new_s_op = Decimal(new_s_wei) / 10**token_decimals
            new_b_op = Decimal(new_b_wei) / 10**token_decimals
            epochs_data["WBTC_USDC"]["supply"][i] = new_s_op
            epochs_data["WBTC_USDC"]["borrow"][i] = new_b_op
            rebalance_log.append({
                "epoch": i + 1,
                "old_supply": old_s_op, "new_supply": new_s_op,
                "old_borrow": old_b_op, "new_borrow": new_b_op,
                "total": Decimal(total_wei) / 10**token_decimals,
            })
        for r in report_rows:
            if r["market"] == "WBTC_USDC":
                r["supply"] = sum(epochs_data["WBTC_USDC"]["supply"])
                r["borrow"] = sum(epochs_data["WBTC_USDC"]["borrow"])
        # rewrite WBTC_USDC supply + borrow files (both sides changed)
        for side, camps in [("supply", wbtc_supply), ("borrow", wbtc_borrow)]:
            for i, camp in enumerate(camps):
                out_path = output_dir / f"WBTC_USDC_{side}_epoch{i + 1}.json"
                with open(out_path, "w") as f:
                    json.dump(camp, f, indent=2)
                    f.write("\n")
            for suffix, subset in [
                ("", camps),
                (f"_epoch1-{SPLIT}", camps[:SPLIT]),
                (f"_epoch{SPLIT + 1}-{epoch_count}", camps[SPLIT:]),
            ]:
                out_path = output_dir / f"WBTC_USDC_{side}{suffix}.json"
                with open(out_path, "w") as f:
                    json.dump(subset, f, indent=2)
                    f.write("\n")
        print("\nWBTC_USDC 80/20 rebalance applied (epoch 1 unchanged):")
        for rl in rebalance_log:
            print(
                f"  Epoch {rl['epoch']:2d}: "
                f"supply {rl['old_supply']:>9,.2f} → {rl['new_supply']:>9,.2f}  "
                f"borrow {rl['old_borrow']:>9,.2f} → {rl['new_borrow']:>9,.2f}  "
                f"(total {rl['total']:,.2f})"
            )

    # --- cross-market bundles (per-epoch and grouped) ---
    if not args.test:
        market_order = [r["market"] for r in report_rows]

        # build one bundle per epoch across all markets and sides
        epoch_bundles = [
            [all_campaigns[mkt][side][i] for mkt in market_order for side in ("supply", "borrow")]
            for i in range(epoch_count)
        ]

        # per-epoch files
        for i, bundle in enumerate(epoch_bundles):
            out_path = output_dir / f"all_campaigns_epoch{i + 1}.json"
            with open(out_path, "w") as f:
                json.dump(bundle, f, indent=2)
                f.write("\n")
        print(f"  all_campaigns_epoch{{1-{epoch_count}}}.json  ({len(market_order) * 2} campaigns each)")

        # grouped files — add any (start, end) range here (1-indexed, inclusive)
        groups = [
            (1, SPLIT),
            (2, 3),
            (SPLIT + 1, epoch_count),
        ]
        for start, end in groups:
            bundle = [c for ep in epoch_bundles[start - 1:end] for c in ep]
            out_path = output_dir / f"all_campaigns_epoch{start}-{end}.json"
            with open(out_path, "w") as f:
                json.dump(bundle, f, indent=2)
                f.write("\n")
            print(f"  all_campaigns_epoch{start}-{end}.json  ({len(bundle)} campaigns)")

    _write_report(output_dir, report_rows, epochs_data, token_decimals, epoch_label="Epoch",
                  test_mode=args.test, adjustments=adjustments, rebalance_log=rebalance_log,
                  epoch_start=epoch_start, epoch_duration=epoch_duration)

    n_ep = min(epoch_count, min(len(epochs_data[m]["supply"]) for m in epochs_data))
    running = Decimal(0)
    print("\nCumulative OP spend after each epoch:")
    for i in range(n_ep):
        epoch_total = sum(
            epochs_data[m][side][i]
            for m in epochs_data
            for side in ("supply", "borrow")
        )
        running += epoch_total
        print(f"  Epoch {i + 1:2d}: {running:>12,.2f} OP  (+{epoch_total:,.2f})")

    folder = output_dir.name
    print(f"\nDone — {total_written} campaign files + report.md in {folder}/")


def _write_report(
    output_dir: Path,
    rows: list[dict],
    epochs_data: dict[str, dict[str, list[Decimal]]],
    token_decimals: int,
    epoch_label: str = "Epoch",
    test_mode: bool = False,
    adjustments: list[dict] | None = None,
    rebalance_log: list[dict] | None = None,
    epoch_start: int = 0,
    epoch_duration: int = 604800,
) -> None:
    from datetime import date, datetime, timezone, timedelta
    CEST = timezone(timedelta(hours=2))

    grand_supply = sum(r["supply"] for r in rows)
    grand_borrow = sum(r["borrow"] for r in rows)
    grand_total  = grand_supply + grand_borrow
    markets = [r["market"] for r in rows]

    def fmt(v: Decimal) -> str:
        return f"{v:,.2f}"

    def fmt_dt(ts: int, tz) -> str:
        return datetime.fromtimestamp(ts, tz=tz).strftime("%d %b %Y %H:%M")

    # --- campaign_summary.md (simple, no adjustment commentary) ---
    simple = [
        "# OP Rewards Campaign Campaign",
        "",
        f"_Generated: {date.today()}_",
        "",
        "## Markets",
        "",
        "| Market | Supply OP | Borrow OP | Total OP |",
        "|---|---:|---:|---:|",
    ]
    for r in rows:
        total = r["supply"] + r["borrow"]
        simple.append(f"| {r['market']} | {fmt(r['supply'])} | {fmt(r['borrow'])} | {fmt(total)} |")
    simple += [
        "",
        "## Epochs",
        "",
    ]
    simple.append("| Epoch | Start (UTC) | Start (CEST) | " + " | ".join(
        f"{m} Supply | {m} Borrow" for m in markets
    ) + " | Epoch Total | Cumulative |")
    simple.append("|" + "|".join(["---"] + ["--:"] * 2 + ["---:"] * (len(markets) * 2 + 2)) + "|")
    _cum = Decimal(0)
    for i in range(len(next(iter(epochs_data.values()))["supply"])):
        ts = epoch_start + i * epoch_duration
        vals = [epochs_data[m][side][i] for m in markets for side in ("supply", "borrow")]
        _ep_total = sum(vals)
        _cum += _ep_total
        simple.append(
            f"| {epoch_label} {i + 1} "
            f"| {fmt_dt(ts, timezone.utc)} | {fmt_dt(ts, CEST)} | "
            + " | ".join(fmt(v) for v in vals)
            + f" | {fmt(_ep_total)} | {fmt(_cum)} |"
        )
    simple += [
        "",
        f"**Grand total: {fmt(grand_total)} OP** "
        f"(Supply {fmt(grand_supply)} / Borrow {fmt(grand_borrow)})",
    ]
    (output_dir / "campaign_summary.md").write_text("\n".join(simple) + "\n")

    # --- report.md (detailed) ---
    title = "# OP Rewards Campaign Report" + (" — TEST MODE (48h epochs × 2, ÷100 amounts)" if test_mode else "")
    lines = [
        title,
        "",
        f"_Generated: {date.today()}_",
        "",
        "## Per-market summary",
        "",
        "| Market | Supply OP | Borrow OP | Total OP |",
        "|---|---:|---:|---:|",
    ]
    for r in rows:
        total = r["supply"] + r["borrow"]
        lines.append(
            f"| {r['market']} | {fmt(r['supply'])} | {fmt(r['borrow'])} | {fmt(total)} |"
        )
    # --- detail table ---
    n_epochs = len(next(iter(epochs_data.values()))["supply"])
    col_headers = []
    for m in markets:
        col_headers += [f"{m} Supply", f"{m} Borrow"]
    date_headers = ["Start (UTC)", "Start (CEST)"]
    col_headers += ["Epoch Total", "Cumulative"]

    lines += [
        "",
        f"## {epoch_label} detail",
        "",
        "| " + " | ".join([epoch_label] + date_headers + col_headers) + " |",
        "|" + "|".join(["---"] * (1 + len(date_headers)) + ["---:"] * len(col_headers)) + "|",
    ]

    col_sums = [Decimal(0)] * (len(markets) * 2)
    cumulative = Decimal(0)
    for i in range(n_epochs):
        start_ts = epoch_start + i * epoch_duration
        end_ts   = epoch_start + (i + 1) * epoch_duration
        date_cells = [
            fmt_dt(start_ts, timezone.utc),
            fmt_dt(start_ts, CEST),
        ]
        values: list[Decimal] = []
        for m in markets:
            values.append(epochs_data[m]["supply"][i])
            values.append(epochs_data[m]["borrow"][i])
        row_total = sum(values)
        cumulative += row_total
        for j, v in enumerate(values):
            col_sums[j] += v
        cells = [fmt(v) for v in values] + [fmt(row_total), fmt(cumulative)]
        lines.append("| " + " | ".join([f"{epoch_label} {i + 1}"] + date_cells + cells) + " |")

    # sum row — date cols blank, Cumulative repeats grand total
    grand = sum(col_sums)
    sum_cells = [f"**{fmt(v)}**" for v in col_sums] + [f"**{fmt(grand)}**", f"**{fmt(grand)}**"]
    lines.append("| **Sum** | " + " | ".join([""] * len(date_headers) + sum_cells) + " |")
    lines += [
        "",
        f"**Grand total: {fmt(grand_total)} OP** "
        f"(Supply {fmt(grand_supply)} / Borrow {fmt(grand_borrow)})",
    ]

    lines += [
        "",
        "## Notes",
        "",
        f"- {len(rows)} markets × 2 sides × {n_epochs} {epoch_label.lower()}s",
        f"- Reward token decimals: {token_decimals}",
        f"- Amounts are exact (computed with `decimal.Decimal`, no float rounding)",
        *(["- **Test mode**: 48h epoch duration, 2 epochs, all amounts ÷ 100"] if test_mode else []),
    ]

    if adjustments:
        total_adj = sum(a["delta_op"] for a in adjustments)
        lines += [
            "",
            "## Merkl minimum floor adjustment",
            "",
            "_Merkl requires a minimum of **1,176 OP per week** per campaign. All `wstETH_WETH` borrow_",
            "_epochs below this threshold were topped up to 1,176 OP. The shortfall was deducted_",
            "_from `WBTC_USDC` borrow in the same epoch so the grand total remains unchanged._",
            "",
            "| Epoch | wstETH_WETH borrow (CSV) | Adjustment | wstETH_WETH borrow (final) | Deducted from WBTC_USDC borrow |",
            "|---|---:|---:|---:|---:|",
        ]
        for a in adjustments:
            lines.append(
                f"| {epoch_label} {a['epoch']} "
                f"| {fmt(a['original_op'])} "
                f"| +{fmt(a['delta_op'])} "
                f"| **1,176.00** "
                f"| −{fmt(a['delta_op'])} |"
            )
        lines += [
            f"| **Total** | | **+{fmt(total_adj)}** | | **−{fmt(total_adj)}** |",
        ]

    (output_dir / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
