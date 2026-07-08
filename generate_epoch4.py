"""Generate epoch-4 campaigns split into two 4-day sub-epochs (4.1 and 4.2).

Epoch 4 is an 8-day window (not 7) with a fixed budget cap of 33,232 OP.
It is split into 4.1 and 4.2, 4 days each. Per-market/side amounts come from the
CSV epoch-4 row as-is (total ~33,059 OP, within the 33,232 cap). Each campaign's
amount is split across the two sub-epochs with a gentle decay (4.2 slightly below
4.1). Post-processing mirrors generate_campaigns.py but at the sub-epoch level:

  * Merkl minimum floor on wstETH_WETH borrow, pro-rated to 4 days: 1,176 * 4/7 = 672 OP.
    Any shortfall is moved from WBTC_USDC borrow so the sub-epoch total is unchanged.
  * WBTC_USDC 80/20 supply/borrow rebalance.

Outputs per-market/side JSON, per-sub-epoch bundles, and epoch4_split_report.md.
"""

import json
import re
from decimal import Decimal
from pathlib import Path

from generate_campaigns import load_json, parse_csv, ts_human, with_human_dates

ROOT = Path(__file__).parent

CONFIG = load_json(ROOT / "config.json")
DECIMALS = CONFIG["rewardTokenDecimals"]

# --- epoch-4 timing (derived from config: epoch 1 start + 3 weekly durations) ---
EPOCH4_INDEX = 3                                    # 0-based CSV epoch-row index
EPOCH4_START = CONFIG["epochStart"] + 3 * CONFIG["epochDuration"]  # 08 Jul 2026 19:00 UTC
SUB_DURATION = 4 * 86400                            # 4 days per sub-epoch
SUBS = [
    ("4.1", EPOCH4_START,                    EPOCH4_START + SUB_DURATION),
    ("4.2", EPOCH4_START + SUB_DURATION,     EPOCH4_START + 2 * SUB_DURATION),
]

BUDGET_CAP = Decimal("33232")                       # max OP available for epoch 4

# --- split shares: 4.2 = 4.1 * weekly_decay^(4/7), summing to 1 (keep decay curve) ---
WEEKLY_DECAY = 0.95
_r = WEEKLY_DECAY ** (4 / 7)                         # per-4-day decay factor (~0.9711)
SHARE = {
    "4.1": Decimal(str(1 / (1 + _r))),              # ~0.5073
    "4.2": Decimal(str(_r / (1 + _r))),             # ~0.4927
}

# Merkl weekly minimum (1,176 OP/campaign) pro-rated to a 4-day sub-campaign.
MERKL_MIN_4D = Decimal("1176") * 4 / 7              # = 672 OP


def op_to_wei(op: Decimal) -> str:
    return str(int(op * 10**DECIMALS))


def discover_markets() -> list[tuple[Path, str]]:
    markets = []
    for p in sorted((ROOT / "csv").glob("*.csv")):
        m = re.search(r"- (.+?) Lending Market\.csv", p.name)
        if m:
            markets.append((p, m.group(1)))
    return markets


def main() -> None:
    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)

    markets = discover_markets()
    market_order = [name for _, name in markets]

    # --- read raw epoch-4 supply/borrow OP per market from the CSVs ---
    raw: dict[str, dict[str, Decimal]] = {}
    for csv_path, market in markets:
        supply_col, borrow_col, epoch_rows = parse_csv(csv_path)
        row = epoch_rows[EPOCH4_INDEX]
        raw[market] = {
            "supply": Decimal(row[supply_col].replace(",", "")),
            "borrow": Decimal(row[borrow_col].replace(",", "")),
        }

    raw_total = sum(v for m in raw.values() for v in m.values())
    if raw_total > BUDGET_CAP:
        raise SystemExit(
            f"Epoch-4 CSV total {raw_total:,.2f} OP exceeds budget cap {BUDGET_CAP:,.0f} OP"
        )

    # --- split each campaign across sub-epochs, then floor + rebalance per sub-epoch ---
    templates = {
        market: {
            "supply": load_json(ROOT / "templates" / f"supply_template_{market}.json"),
            "borrow": load_json(ROOT / "templates" / f"borrow_template_{market}.json"),
        }
        for _, market in markets
    }
    market_urls = {
        market: (
            f"https://www.curve.finance/lend/optimism/markets/{templates[market]['borrow']['controller']}"
            if "controller" in templates[market]["borrow"] else None
        )
        for _, market in markets
    }

    total_written = 0
    report_sub: dict[str, dict[str, dict[str, Decimal]]] = {}   # sub -> market -> side -> OP
    adjustments: list[dict] = []
    rebalance_log: list[dict] = []
    bundles: dict[str, list] = {}

    for sub, start_ts, end_ts in SUBS:
        share = SHARE[sub]
        amt = {
            m: {"supply": raw[m]["supply"] * share, "borrow": raw[m]["borrow"] * share}
            for m in market_order
        }

        # Merkl minimum floor (pro-rated) on wstETH_WETH borrow; shortfall from WBTC_USDC borrow
        if "wstETH_WETH" in amt and "WBTC_USDC" in amt:
            ww_b = amt["wstETH_WETH"]["borrow"]
            if ww_b < MERKL_MIN_4D:
                delta = MERKL_MIN_4D - ww_b
                amt["wstETH_WETH"]["borrow"] = MERKL_MIN_4D
                amt["WBTC_USDC"]["borrow"] -= delta
                adjustments.append({"sub": sub, "original_op": ww_b, "delta_op": delta})

        # WBTC_USDC 80/20 supply/borrow rebalance
        if "WBTC_USDC" in amt:
            tot = amt["WBTC_USDC"]["supply"] + amt["WBTC_USDC"]["borrow"]
            old_s, old_b = amt["WBTC_USDC"]["supply"], amt["WBTC_USDC"]["borrow"]
            amt["WBTC_USDC"]["supply"] = tot * Decimal("0.80")
            amt["WBTC_USDC"]["borrow"] = tot * Decimal("0.20")
            rebalance_log.append({
                "sub": sub, "old_supply": old_s, "new_supply": amt["WBTC_USDC"]["supply"],
                "old_borrow": old_b, "new_borrow": amt["WBTC_USDC"]["borrow"], "total": tot,
            })

        report_sub[sub] = amt

        # write per-market/side JSON files + collect the sub-epoch bundle
        suffix = sub.replace(".", "_")   # "4.1" -> "4_1" for filenames
        bundle: list[dict] = []
        for market in market_order:
            for side in ("supply", "borrow"):
                campaign = dict(templates[market][side])
                campaign.update({k: v for k, v in CONFIG.items()
                                 if k not in ("epochStart", "epochStart_human",
                                              "epochDuration", "epochCount", "rewardTokenDecimals")})
                campaign["startTimestamp"] = start_ts
                campaign["endTimestamp"] = end_ts
                campaign["amount"] = op_to_wei(amt[market][side])
                if market_urls[market]:
                    campaign["url"] = market_urls[market]
                campaign = with_human_dates(campaign, start_ts, end_ts)

                out_path = output_dir / f"{market}_{side}_epoch{suffix}.json"
                out_path.write_text(json.dumps(campaign, indent=2) + "\n")
                bundle.append(campaign)
                total_written += 1

        bundles[sub] = bundle
        out_path = output_dir / f"all_campaigns_epoch{suffix}.json"
        out_path.write_text(json.dumps(bundle, indent=2) + "\n")
        total_written += 1

    # combined 4.1 + 4.2 bundle
    combined = bundles["4.1"] + bundles["4.2"]
    (output_dir / "all_campaigns_epoch4_1-4_2.json").write_text(
        json.dumps(combined, indent=2) + "\n"
    )
    total_written += 1

    _write_report(output_dir, market_order, report_sub, raw, adjustments, rebalance_log)

    # --- console summary ---
    print(f"Epoch 4 split into 4.1 + 4.2 (4 days each), start {ts_human(EPOCH4_START)}")
    print(f"Shares: 4.1 = {SHARE['4.1']:.4f}, 4.2 = {SHARE['4.2']:.4f}  (weekly decay {WEEKLY_DECAY})")
    print(f"Merkl min pro-rated to 4 days: {MERKL_MIN_4D:.2f} OP/campaign\n")
    grand = Decimal(0)
    for sub, *_ in SUBS:
        sub_total = sum(v for m in report_sub[sub].values() for v in m.values())
        grand += sub_total
        print(f"  Epoch {sub}: {sub_total:>10,.2f} OP")
    print(f"  {'Total':>9}: {grand:>10,.2f} OP  (cap {BUDGET_CAP:,.0f} OP, headroom {BUDGET_CAP - grand:,.2f})")
    print(f"\nDone — {total_written} files + epoch4_split_report.md in {output_dir.name}/")


def _write_report(output_dir, market_order, report_sub, raw, adjustments, rebalance_log):
    from datetime import date, datetime, timezone, timedelta
    CEST = timezone(timedelta(hours=2))

    def fmt(v: Decimal) -> str:
        return f"{v:,.2f}"

    def fmt_dt(ts, tz):
        return datetime.fromtimestamp(ts, tz=tz).strftime("%d %b %Y %H:%M")

    lines = [
        "# OP Rewards — Epoch 4 Split (4.1 + 4.2)",
        "",
        f"_Generated: {date.today()}_",
        "",
        "Epoch 4 is an **8-day** window split into two **4-day** sub-epochs.",
        f"Budget cap **{BUDGET_CAP:,.0f} OP**; amounts taken from the CSV epoch-4 row as-is.",
        "Amounts split with a gentle decay (4.2 below 4.1); wstETH_WETH borrow floored at the",
        f"pro-rated Merkl minimum ({MERKL_MIN_4D:.0f} OP = 1,176 × 4/7); WBTC_USDC rebalanced 80/20.",
        "",
        "## Sub-epochs",
        "",
        "| Sub-epoch | Start (UTC) | End (UTC) | Start (CEST) | Days |",
        "|---|---|---|---|--:|",
    ]
    for sub, start_ts, end_ts in SUBS:
        lines.append(
            f"| Epoch {sub} | {fmt_dt(start_ts, timezone.utc)} | {fmt_dt(end_ts, timezone.utc)} "
            f"| {fmt_dt(start_ts, CEST)} | 4 |"
        )

    # per-market/side table
    col_headers = []
    for m in market_order:
        col_headers += [f"{m} Supply", f"{m} Borrow"]
    lines += [
        "",
        "## Amounts (OP)",
        "",
        "| Sub-epoch | " + " | ".join(col_headers) + " | Total |",
        "|" + "|".join(["---"] + ["---:"] * (len(col_headers) + 1)) + "|",
    ]
    col_sums = [Decimal(0)] * len(col_headers)
    grand = Decimal(0)
    for sub, *_ in SUBS:
        vals = []
        for m in market_order:
            vals += [report_sub[sub][m]["supply"], report_sub[sub][m]["borrow"]]
        row_total = sum(vals)
        grand += row_total
        for j, v in enumerate(vals):
            col_sums[j] += v
        lines.append(f"| Epoch {sub} | " + " | ".join(fmt(v) for v in vals) + f" | {fmt(row_total)} |")
    lines.append(
        "| **Total** | " + " | ".join(f"**{fmt(v)}**" for v in col_sums)
        + f" | **{fmt(grand)}** |"
    )

    if adjustments:
        lines += [
            "",
            "## Merkl minimum floor (pro-rated to 4 days)",
            "",
            f"_wstETH_WETH borrow floored to {MERKL_MIN_4D:.0f} OP per sub-epoch; shortfall deducted from WBTC_USDC borrow._",
            "",
            "| Sub-epoch | wstETH_WETH borrow (split) | Adjustment | Final |",
            "|---|---:|---:|---:|",
        ]
        for a in adjustments:
            lines.append(
                f"| Epoch {a['sub']} | {fmt(a['original_op'])} | +{fmt(a['delta_op'])} | {fmt(MERKL_MIN_4D)} |"
            )

    if rebalance_log:
        lines += [
            "",
            "## WBTC_USDC 80/20 rebalance",
            "",
            "| Sub-epoch | Supply (before → after) | Borrow (before → after) | Market total |",
            "|---|---|---|---:|",
        ]
        for rl in rebalance_log:
            lines.append(
                f"| Epoch {rl['sub']} | {fmt(rl['old_supply'])} → {fmt(rl['new_supply'])} "
                f"| {fmt(rl['old_borrow'])} → {fmt(rl['new_borrow'])} | {fmt(rl['total'])} |"
            )

    (output_dir / "epoch4_split_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
