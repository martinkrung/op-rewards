import csv
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).parent

EPOCH_DURATION = 86400        # 1 day in seconds
DAYS_PER_WEEK  = 7
N_WEEKS        = 8
N_DAYS         = N_WEEKS * DAYS_PER_WEEK   # 56


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def ts_human(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def with_human_dates(campaign: dict, start_ts: int, end_ts: int) -> dict:
    result = {}
    for key, val in campaign.items():
        result[key] = val
        if key == "startTimestamp":
            result["startTimestamp_human"] = ts_human(start_ts)
        elif key == "endTimestamp":
            result["endTimestamp_human"] = ts_human(end_ts)
    return result


def dec_wei(amount_str: str, decimals: int) -> str:
    return str(int(Decimal(amount_str.replace(",", "")) * 10**decimals))


def interpolate_daily(weekly_amounts: list[Decimal]) -> list[Decimal]:
    """
    Smooth the 8 weekly OP amounts into 56 daily amounts via linear interpolation.
    Each week's amount is assigned to its midpoint day; values between midpoints
    are linearly interpolated. Result is normalized to preserve the exact total.
    """
    # daily rate for each week (OP/day)
    rates = [w / DAYS_PER_WEEK for w in weekly_amounts]

    # midpoint of each week in day-space (0-indexed)
    mids = [w * DAYS_PER_WEEK + (DAYS_PER_WEEK - 1) / 2.0 for w in range(N_WEEKS)]

    daily = []
    for day in range(N_DAYS):
        d = day + 0.5  # centre of day
        if d <= mids[0]:
            val = rates[0]
        elif d >= mids[-1]:
            val = rates[-1]
        else:
            for i in range(len(mids) - 1):
                if mids[i] <= d <= mids[i + 1]:
                    t = Decimal(str((d - mids[i]) / (mids[i + 1] - mids[i])))
                    val = rates[i] * (1 - t) + rates[i + 1] * t
                    break
        daily.append(val)

    # normalize to exact original total
    total = sum(weekly_amounts)
    daily_sum = sum(daily)
    return [v * total / daily_sum for v in daily]


def parse_csv(path: Path) -> tuple[int, int, list[list[str]]]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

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
    op_cols = [i for i, h in enumerate(header) if h.strip() == "OP"]
    if len(op_cols) < 2:
        raise ValueError(
            f"Expected ≥2 'OP' columns in header, found {len(op_cols)}: {path.name}"
        )

    epoch_rows: list[list[str]] = []
    for row in rows[header_idx + 1:]:
        if row and re.match(r"^\d", row[0].strip()):
            epoch_rows.append(row)

    return op_cols[0], op_cols[1], epoch_rows


def main() -> None:
    config = load_json(ROOT / "config.json")
    epoch_start    = config.pop("epochStart")
    config.pop("epochDuration")   # replaced by EPOCH_DURATION
    config.pop("epochCount")      # replaced by N_DAYS
    token_decimals = config.pop("rewardTokenDecimals")

    output_dir = ROOT / "output_daily"
    output_dir.mkdir(exist_ok=True)

    csv_files = sorted((ROOT / "csv").glob("*.csv"))
    if not csv_files:
        print("No CSV files found in csv/", file=sys.stderr)
        sys.exit(1)

    total_written = 0
    report_rows: list[dict] = []
    epochs_data: dict[str, dict[str, list[Decimal]]] = {}  # [market][side] = [amt_day1, ...]

    for csv_path in csv_files:
        m = re.search(r"- (.+?) Lending Market\.csv", csv_path.name)
        if not m:
            print(f"Skipping {csv_path.name}: cannot extract market name", file=sys.stderr)
            continue
        market = m.group(1)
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

        supply_op_col, borrow_op_col, weekly_rows = parse_csv(csv_path)

        if len(weekly_rows) != N_WEEKS:
            print(
                f"  WARNING: expected {N_WEEKS} weekly rows, found {len(weekly_rows)}",
                file=sys.stderr,
            )

        # Extract weekly OP amounts and interpolate to daily
        supply_weekly = [Decimal(r[supply_op_col].replace(",", "")) for r in weekly_rows[:N_WEEKS]]
        borrow_weekly = [Decimal(r[borrow_op_col].replace(",", "")) for r in weekly_rows[:N_WEEKS]]

        supply_daily = interpolate_daily(supply_weekly)
        borrow_daily = interpolate_daily(borrow_weekly)

        combined: dict[str, list] = {"supply": [], "borrow": []}
        op_totals: dict[str, Decimal] = {"supply": Decimal(0), "borrow": Decimal(0)}
        epochs_data[market] = {"supply": [], "borrow": []}

        for day in range(N_DAYS):
            start_ts = epoch_start + day * EPOCH_DURATION
            end_ts   = epoch_start + (day + 1) * EPOCH_DURATION

            for side, template, daily_amounts in [
                ("supply", supply_tpl, supply_daily),
                ("borrow", borrow_tpl, borrow_daily),
            ]:
                amount_wei = str(int(daily_amounts[day] * 10**token_decimals))

                campaign = dict(template)
                campaign.update(config)
                campaign["startTimestamp"] = start_ts
                campaign["endTimestamp"]   = end_ts
                campaign["amount"]         = amount_wei
                campaign = with_human_dates(campaign, start_ts, end_ts)

                out_path = output_dir / f"{market}_{side}_day{day + 1:02d}.json"
                with open(out_path, "w") as f:
                    json.dump(campaign, f, indent=2)
                    f.write("\n")

                amount_op = Decimal(amount_wei) / 10**token_decimals
                combined[side].append(campaign)
                op_totals[side] += amount_op
                epochs_data[market][side].append(amount_op)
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
        print(f"  {N_DAYS * 2} day files + 2 combined files written")

    _write_report(output_dir, report_rows, epochs_data, token_decimals, epoch_label="Day")
    print(f"\nDone — {total_written} campaign files + report.md in output_daily/")


def _write_report(
    output_dir: Path,
    rows: list[dict],
    epochs_data: dict[str, dict[str, list[Decimal]]],
    token_decimals: int,
    epoch_label: str = "Day",
) -> None:
    from datetime import date

    grand_supply = sum(r["supply"] for r in rows)
    grand_borrow = sum(r["borrow"] for r in rows)
    grand_total  = grand_supply + grand_borrow
    markets = [r["market"] for r in rows]

    def fmt(v: Decimal) -> str:
        return f"{v:,.2f}"

    lines = [
        "# OP Rewards Campaign Report — Daily",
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
    lines += [
        f"| **Grand total** | **{fmt(grand_supply)}** | **{fmt(grand_borrow)}** | **{fmt(grand_total)}** |",
    ]

    # --- detail table ---
    n_epochs = len(next(iter(epochs_data.values()))["supply"])
    col_headers = []
    for m in markets:
        col_headers += [f"{m} Supply", f"{m} Borrow"]
    col_headers.append("Row Total")

    lines += [
        "",
        f"## {epoch_label} detail",
        "",
        "| " + " | ".join([epoch_label] + col_headers) + " |",
        "|" + "|".join(["---"] + ["---:"] * len(col_headers)) + "|",
    ]

    col_sums = [Decimal(0)] * (len(markets) * 2)
    for i in range(n_epochs):
        values: list[Decimal] = []
        for m in markets:
            values.append(epochs_data[m]["supply"][i])
            values.append(epochs_data[m]["borrow"][i])
        row_total = sum(values)
        for j, v in enumerate(values):
            col_sums[j] += v
        cells = [fmt(v) for v in values] + [fmt(row_total)]
        lines.append("| " + " | ".join([f"{epoch_label} {i + 1}"] + cells) + " |")

    grand = sum(col_sums)
    sum_cells = [f"**{fmt(v)}**" for v in col_sums] + [f"**{fmt(grand)}**"]
    lines.append("| **Sum** | " + " | ".join(sum_cells) + " |")

    lines += [
        "",
        "## Notes",
        "",
        f"- {len(rows)} markets × 2 sides × {n_epochs} {epoch_label.lower()}s (1-day campaigns)",
        f"- Weekly amounts from CSV smoothly interpolated to daily via linear interpolation",
        f"- Each market total is preserved exactly from the weekly schedule",
        f"- Reward token decimals: {token_decimals}",
    ]

    (output_dir / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
