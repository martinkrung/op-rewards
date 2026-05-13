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
    config = load_json(ROOT / "config.json")
    epoch_start    = config.pop("epochStart")
    epoch_duration = config.pop("epochDuration")
    epoch_count    = config.pop("epochCount")
    token_decimals = config.pop("rewardTokenDecimals")
    # anything left in config (e.g. creator) is merged into every campaign output

    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)

    csv_files = sorted((ROOT / "csv").glob("*.csv"))
    if not csv_files:
        print("No CSV files found in csv/", file=sys.stderr)
        sys.exit(1)

    total_written = 0
    report_rows: list[dict] = []  # one entry per market

    for csv_path in csv_files:
        m = re.search(r"- (.+?) Lending Market\.csv", csv_path.name)
        if not m:
            print(f"Skipping {csv_path.name}: cannot extract market name", file=sys.stderr)
            continue
        market = m.group(1)
        print(f"Processing {market} ...")

        # Require market-specific templates
        supply_tpl_path = ROOT / "templates" / f"supply_template_{market}.json"
        borrow_tpl_path = ROOT / "templates" / f"borrow_template_{market}.json"
        missing = [p for p in (supply_tpl_path, borrow_tpl_path) if not p.exists()]
        if missing:
            for p in missing:
                print(f"  ERROR: missing template {p.relative_to(ROOT)}", file=sys.stderr)
            sys.exit(1)

        supply_tpl = load_json(supply_tpl_path)
        borrow_tpl = load_json(borrow_tpl_path)

        supply_op_col, borrow_op_col, epoch_rows = parse_csv(csv_path)

        if len(epoch_rows) != epoch_count:
            print(
                f"  WARNING: expected {epoch_count} epoch rows, found {len(epoch_rows)}",
                file=sys.stderr,
            )

        combined: dict[str, list] = {"supply": [], "borrow": []}
        op_totals: dict[str, Decimal] = {"supply": Decimal(0), "borrow": Decimal(0)}

        for i, row in enumerate(epoch_rows[:epoch_count]):
            start_ts = epoch_start + i * epoch_duration
            end_ts   = epoch_start + (i + 1) * epoch_duration

            for side, template, op_col in [
                ("supply", supply_tpl, supply_op_col),
                ("borrow", borrow_tpl, borrow_op_col),
            ]:
                campaign = dict(template)
                campaign.update(config)
                campaign["startTimestamp"] = start_ts
                campaign["endTimestamp"]   = end_ts
                campaign["amount"]         = to_wei(row[op_col], token_decimals)
                campaign = with_human_dates(campaign, start_ts, end_ts)

                out_path = output_dir / f"{market}_{side}_epoch{i + 1}.json"
                with open(out_path, "w") as f:
                    json.dump(campaign, f, indent=2)
                    f.write("\n")

                combined[side].append(campaign)
                op_totals[side] += Decimal(campaign["amount"]) / 10**token_decimals
                total_written += 1

        for side, campaigns in combined.items():
            out_path = output_dir / f"{market}_{side}.json"
            with open(out_path, "w") as f:
                json.dump(campaigns, f, indent=2)
                f.write("\n")

        report_rows.append({
            "market": market,
            "supply": op_totals["supply"],
            "borrow": op_totals["borrow"],
        })
        print(f"  {epoch_count * 2} epoch files + 2 combined files written")

    _write_report(output_dir, report_rows, token_decimals)
    print(f"\nDone — {total_written} campaign files + report.md in output/")


def _write_report(output_dir: Path, rows: list[dict], token_decimals: int) -> None:
    from datetime import date

    grand_supply = sum(r["supply"] for r in rows)
    grand_borrow = sum(r["borrow"] for r in rows)
    grand_total  = grand_supply + grand_borrow

    def fmt(v: Decimal) -> str:
        return f"{v:,.2f}"

    lines = [
        "# OP Rewards Campaign Report",
        "",
        f"_Generated: {date.today()}_",
        "",
        "## Per-market breakdown",
        "",
        "| Market | Supply OP | Borrow OP | Total OP |",
        "|---|---:|---:|---:|",
    ]
    for r in rows:
        total = r["supply"] + r["borrow"]
        lines.append(
            f"| {r['market']} | {fmt(r['supply'])} | {fmt(r['borrow'])} | {fmt(total)} |"
        )
    lines += [
        f"| **Grand total** | **{fmt(grand_supply)}** | **{fmt(grand_borrow)}** | **{fmt(grand_total)}** |",
        "",
        "## Notes",
        "",
        f"- {len(rows)} markets × 2 sides × 8 epochs",
        f"- Reward token decimals: {token_decimals}",
        f"- Amounts are exact (computed with `decimal.Decimal`, no float rounding)",
    ]

    report_path = output_dir / "report.md"
    report_path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
