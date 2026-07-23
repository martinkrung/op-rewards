import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).parent

WEEKLY = 604800          # 7 days
DAY = 86400

# --- epoch schedule -------------------------------------------------------
# Epoch 4 is an 8-day window split into two 4-day sub-epochs (4.1, 4.2).
# Because epoch 4 runs 8 days (not 7), every epoch from 5 on starts 1 day later.
# Each slot: (label, csv_row_index, fraction_of_csv_row, duration_days).
# csv_index is 0-based into the CSV epoch rows; 4.1 and 4.2 both draw from the
# epoch-4 row (index 3), each taking a decayed fraction that sums to 1.
WEEKLY_DECAY = 0.95
_R4 = WEEKLY_DECAY ** (4 / 7)                 # per-4-day decay factor (~0.9711)
SHARE_41 = Decimal(str(1 / (1 + _R4)))        # ~0.5073
SHARE_42 = Decimal(str(_R4 / (1 + _R4)))      # ~0.4927

SLOTS_DEF = [
    ("1",   0, Decimal(1), 7),
    ("2",   1, Decimal(1), 7),
    ("3",   2, Decimal(1), 7),
    ("4.1", 3, SHARE_41,   4),
    ("4.2", 3, SHARE_42,   4),
    ("5",   4, Decimal(1), 7),
    ("6",   5, Decimal(1), 7),
]

# --- taper / wind-down epochs 7-10 ---------------------------------------
# These are NOT read from the CSV. Each epoch's grand total is 2/3 of the
# previous epoch, anchored to epoch 6 (which stays CSV-driven at 80/20).
# The (2/3) chain intentionally does NOT consume the whole remaining budget —
# whatever is left over after epoch 10 stays unallocated.
# Every epoch-6 per-market total is scaled by (2/3)**power, then split between
# supply and borrow by that epoch's supply_fraction (applied to all 3 markets).
# Ratio shift: ep6 80/20 -> ep7 66/33 -> ep8 50/50 -> ep9 33/67 -> ep10 0/100.
# Epoch 11 repeats epoch 10 (same power, so same total), not a further decay step.
# Each entry: (label, supply_fraction, duration_days, decay_power).
TAPER_DECAY = Decimal(2) / Decimal(3)
TAPER_DEF = [
    ("7",  Decimal(2) / Decimal(3), 7, 1),   # 66 / 33
    ("8",  Decimal(1) / Decimal(2), 7, 2),   # 50 / 50
    ("9",  Decimal(1) / Decimal(3), 7, 3),   # 33 / 67
    ("10", Decimal(0),              7, 4),   #  0 / 100  (borrow only)
    ("11", Decimal(0),              7, 4),   #  0 / 100  (same total as ep10)
]

# One-off manual nudge: 4.2's end pushed +1h (16 Jul 2026 19:00 -> 20:00 UTC), cascading
# epochs 5-8 start times +1h to stay back-to-back. "days" (OP fraction/floor calc) is
# untouched, so this doesn't change any OP amount.
SLOT_EXTRA_SECONDS = {"4.2": 3600}

MERKL_MIN_WEEK = Decimal("1176")   # Merkl weekly minimum per campaign (pro-rated by days/7)

# Actual OP remaining for the wind-down epochs 7-11 (the CSV grant rounds 0.48 OP
# high). After the full-grant top-up, the overshoot is trimmed off epoch 11 only.
TAPER_POOL = Decimal("55582.40")


def days_label(duration_seconds: int) -> str:
    d, rem = divmod(duration_seconds, DAY)
    return str(d) if rem == 0 else f"{d}+{rem // 3600}h"


def build_schedule(base: int) -> list[dict]:
    slots, t = [], base
    for label, idx, frac, days in SLOTS_DEF:
        duration = days * DAY + SLOT_EXTRA_SECONDS.get(label, 0)
        slots.append({
            "label": label, "mode": "csv", "csv_index": idx, "fraction": frac,
            "days": days, "start": t, "end": t + duration,
        })
        t += duration
    for label, supply_frac, days, power in TAPER_DEF:
        duration = days * DAY + SLOT_EXTRA_SECONDS.get(label, 0)
        slots.append({
            "label": label, "mode": "taper", "taper_power": power,
            "supply_fraction": supply_frac, "days": days,
            "start": t, "end": t + duration,
        })
        t += duration
    return slots


def apply_merkl_floor(op, slots, indices, adjustments) -> None:
    """Top up wstETH_WETH borrow to the pro-rated Merkl minimum on the given slot
    indices, deducting the shortfall from WBTC_USDC borrow so the slot total is
    unchanged. Appends one entry per adjustment to `adjustments` (in slot order)."""
    if not ("wstETH_WETH" in op and "WBTC_USDC" in op):
        return
    for si in indices:
        slot = slots[si]
        duration_days = Decimal(slot["end"] - slot["start"]) / Decimal(DAY)
        min_op = MERKL_MIN_WEEK * duration_days / 7
        ww = op["wstETH_WETH"]["borrow"][si]
        if ww < min_op:
            delta = min_op - ww
            op["wstETH_WETH"]["borrow"][si] = min_op
            op["WBTC_USDC"]["borrow"][si] -= delta
            adjustments.append({
                "label": slot["label"], "original_op": ww,
                "delta_op": delta, "floor": min_op,
            })


def apply_taper_floor(op, slots, indices, market_order, log) -> None:
    """Lift every below-minimum campaign in the given slots up to the pro-rated
    Merkl minimum (1,176 OP/week), funding the top-ups from the *excess* (amount
    above the floor) of the other campaigns in the same slot, proportionally — so
    no campaign is pushed below the floor and each slot's total is unchanged.
    Zero-amount campaigns (e.g. epoch 10 supply at 0/100) are ignored: they emit
    no campaign, so there is nothing to floor."""
    for si in indices:
        slot = slots[si]
        duration_days = Decimal(slot["end"] - slot["start"]) / Decimal(DAY)
        min_op = MERKL_MIN_WEEK * duration_days / 7
        deficit = Decimal(0)
        topped = []
        for m in market_order:
            for side in ("supply", "borrow"):
                v = op[m][side][si]
                if 0 < v < min_op:
                    deficit += min_op - v
                    topped.append({"market": m, "side": side, "original_op": v})
                    op[m][side][si] = min_op
        if deficit == 0:
            continue
        donors = [(m, side, op[m][side][si] - min_op)
                  for m in market_order for side in ("supply", "borrow")
                  if op[m][side][si] > min_op]
        excess = sum(e for _, _, e in donors)
        if excess < deficit:
            raise ValueError(
                f"epoch {slot['label']}: headroom above Merkl floor ({excess:.2f} OP) "
                f"cannot fund the top-ups ({deficit:.2f} OP)")
        for m, side, e in donors:
            op[m][side][si] -= deficit * (e / excess)
        log.append({"label": slot["label"], "floor": min_op,
                    "deficit": deficit, "topped": topped})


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


def op_to_wei(op: Decimal, decimals: int) -> str:
    return str(int(op * 10**decimals))


def suffix_for(label: str) -> str:
    return "epoch" + label.replace(".", "_")   # "4.1" -> "epoch4_1"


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

    # Collect epoch data rows (col 0 starts with a digit)
    epoch_rows: list[list[str]] = []
    for row in rows[header_idx + 1 :]:
        if row and re.match(r"^\d", row[0].strip()):
            epoch_rows.append(row)

    return supply_op_col, borrow_op_col, epoch_rows


def discover_markets(all_csv_files: list[Path]) -> list[tuple[Path, str]]:
    markets = []
    for csv_path in all_csv_files:
        m = re.search(r"- (.+?) Lending Market\.csv", csv_path.name)
        if not m:
            print(f"Skipping {csv_path.name}: cannot extract market name", file=sys.stderr)
            continue
        markets.append((csv_path, m.group(1)))
    return markets


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Test mode: 8h epoch, amounts fixed")
    args = parser.parse_args()

    config = load_json(ROOT / "config.json")
    epoch_start = config.pop("epochStart")
    config.pop("epochStart_human", None)      # human-readable comment, not written to output
    config.pop("epochDuration", None)
    config.pop("epochCount", None)
    token_decimals = config.pop("rewardTokenDecimals")
    # anything left in config (e.g. creator) is merged into every campaign output

    if args.test:
        _run_test(config, token_decimals)
        return

    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    # wipe stale campaign JSON so removed/renamed slots don't linger
    for f in output_dir.glob("*.json"):
        f.unlink()

    all_csv_files = sorted((ROOT / "csv").glob("*.csv"))
    if not all_csv_files:
        print("No CSV files found in csv/", file=sys.stderr)
        sys.exit(1)

    markets = discover_markets(all_csv_files)
    market_order = [name for _, name in markets]
    slots = build_schedule(epoch_start)

    # --- read raw per-slot OP amounts from CSVs ---------------------------
    templates: dict[str, dict] = {}
    market_urls: dict[str, str | None] = {}
    op: dict[str, dict[str, list[Decimal]]] = {}   # op[market][side] = [per-slot Decimal OP]
    budget_total = Decimal(0)   # full grant = every CSV epoch row, both sides, all markets

    for csv_path, market in markets:
        supply_tpl_path = ROOT / "templates" / f"supply_template_{market}.json"
        borrow_tpl_path = ROOT / "templates" / f"borrow_template_{market}.json"
        missing = [p for p in (supply_tpl_path, borrow_tpl_path) if not p.exists()]
        if missing:
            for p in missing:
                print(f"  ERROR: missing template {p.relative_to(ROOT)}", file=sys.stderr)
            sys.exit(1)

        templates[market] = {
            "supply": load_json(supply_tpl_path),
            "borrow": load_json(borrow_tpl_path),
        }
        market_urls[market] = (
            f"https://www.curve.finance/lend/optimism/markets/{templates[market]['borrow']['controller']}"
            if "controller" in templates[market]["borrow"] else None
        )

        supply_col, borrow_col, epoch_rows = parse_csv(csv_path)
        for row in epoch_rows:
            budget_total += (Decimal(row[supply_col].replace(",", ""))
                             + Decimal(row[borrow_col].replace(",", "")))
        needed = max(s["csv_index"] for s in slots if s["mode"] == "csv") + 1
        if len(epoch_rows) < needed:
            print(f"  WARNING: {market}: need {needed} epoch rows, found {len(epoch_rows)}",
                  file=sys.stderr)

        op[market] = {"supply": [], "borrow": []}
        for slot in slots:
            if slot["mode"] != "csv":
                # taper slots (7-10) are computed from epoch 6 after floor/rebalance
                op[market]["supply"].append(Decimal(0))
                op[market]["borrow"].append(Decimal(0))
                continue
            row = epoch_rows[slot["csv_index"]]
            op[market]["supply"].append(
                Decimal(row[supply_col].replace(",", "")) * slot["fraction"])
            op[market]["borrow"].append(
                Decimal(row[borrow_col].replace(",", "")) * slot["fraction"])
        print(f"Processing {market} ...")

    # --- CSV-epoch (1-6) Merkl floor, pro-rated by elapsed duration/7, on wstETH_WETH borrow ---
    # Shortfall transferred from WBTC_USDC borrow so each slot's total is unchanged.
    csv_idx = [i for i, s in enumerate(slots) if s["mode"] == "csv"]
    adjustments: list[dict] = []
    apply_merkl_floor(op, slots, csv_idx, adjustments)

    # --- WBTC_USDC 80/20 supply/borrow rebalance (CSV epochs except epoch 1) ---
    rebalance_log: list[dict] = []
    if "WBTC_USDC" in op:
        for si in csv_idx:
            slot = slots[si]
            if slot["label"] == "1":       # epoch 1 already paid — leave untouched
                continue
            s_op = op["WBTC_USDC"]["supply"][si]
            b_op = op["WBTC_USDC"]["borrow"][si]
            tot = s_op + b_op
            new_s = tot * Decimal("0.80")
            new_b = tot * Decimal("0.20")
            op["WBTC_USDC"]["supply"][si] = new_s
            op["WBTC_USDC"]["borrow"][si] = new_b
            rebalance_log.append({
                "label": slot["label"], "old_supply": s_op, "new_supply": new_s,
                "old_borrow": b_op, "new_borrow": new_b, "total": tot,
            })

    # --- taper epochs 7-10: (2/3)^power of each market's finalized epoch-6 total, ---
    # split supply/borrow by the epoch's ratio (applied to every market). ---
    ep6_i = next(i for i, s in enumerate(slots) if s["label"] == "6")
    for si, slot in enumerate(slots):
        if slot["mode"] != "taper":
            continue
        mult = TAPER_DECAY ** slot["taper_power"]
        s_frac = slot["supply_fraction"]
        for market in market_order:
            market_ep6 = op[market]["supply"][ep6_i] + op[market]["borrow"][ep6_i]
            market_total = market_ep6 * mult
            op[market]["supply"][si] = market_total * s_frac
            op[market]["borrow"][si] = market_total * (Decimal(1) - s_frac)

    # taper epochs honor the Merkl floor on ALL campaigns, not just wstETH_WETH borrow:
    # after the 2/3 taper some supply/borrow campaigns dip below 1,176 OP/week (e.g.
    # ep9 wstETH_USDC & wstETH_WETH supply, ep10 wstETH_WETH borrow). Lift them to the
    # floor and draw the shortfall proportionally from the rest of the epoch.
    taper_idx = [i for i, s in enumerate(slots) if s["mode"] == "taper"]
    taper_floor_log: list[dict] = []
    apply_taper_floor(op, slots, taper_idx, market_order, taper_floor_log)

    # --- spend the remaining grant: scale the 6 borrow campaigns of epochs 10 & 11 ---
    # (3 markets × 2 epochs) up proportionally so cumulative spend == the full grant.
    spend_idx = [i for i, s in enumerate(slots) if s["label"] in ("10", "11")]
    spent = sum(op[m][side][i] for m in market_order for side in ("supply", "borrow")
                for i in range(len(slots)))
    leftover = budget_total - spent
    spend_base = sum(op[m]["borrow"][i] for i in spend_idx for m in market_order)
    leftover_scale = None
    if leftover > 0 and spend_base > 0:
        leftover_scale = (spend_base + leftover) / spend_base
        for i in spend_idx:
            for m in market_order:
                op[m]["borrow"][i] *= leftover_scale

    # --- cap epochs 7-11 at the actual remaining pool, trimming epoch 11 only ---
    taper_sum = sum(op[m][side][i] for i in taper_idx
                    for m in market_order for side in ("supply", "borrow"))
    pool_trim = taper_sum - TAPER_POOL
    ep11_i = next(i for i, s in enumerate(slots) if s["label"] == "11")
    ep11_base = sum(op[m]["borrow"][ep11_i] for m in market_order)
    if pool_trim > 0 and ep11_base > pool_trim:
        scale = (ep11_base - pool_trim) / ep11_base
        for m in market_order:
            op[m]["borrow"][ep11_i] *= scale
    else:
        pool_trim = Decimal(0)

    # --- emit campaign JSON ------------------------------------------------
    total_written = 0
    campaigns: dict[str, dict[str, list[dict]]] = {m: {"supply": [], "borrow": []} for m in market_order}

    for market in market_order:
        for side in ("supply", "borrow"):
            for si, slot in enumerate(slots):
                campaign = dict(templates[market][side])
                campaign.update(config)
                campaign["startTimestamp"] = slot["start"]
                campaign["endTimestamp"] = slot["end"]
                campaign["amount"] = op_to_wei(op[market][side][si], token_decimals)
                if market_urls[market]:
                    campaign["url"] = market_urls[market]
                campaign = with_human_dates(campaign, slot["start"], slot["end"])
                campaigns[market][side].append(campaign)

                if campaign["amount"] == "0":
                    continue   # e.g. epoch 10 supply (0/100 ratio) — no campaign
                out = output_dir / f"{market}_{side}_{suffix_for(slot['label'])}.json"
                out.write_text(json.dumps(campaign, indent=2) + "\n")
                total_written += 1

            # per-market/side combined (all slots) + slot groups
            _write_groups(output_dir, f"{market}_{side}", campaigns[market][side], slots)

    # --- cross-market bundles ---------------------------------------------
    for si, slot in enumerate(slots):
        bundle = nonzero(campaigns[m][side][si] for m in market_order for side in ("supply", "borrow"))
        (output_dir / f"all_campaigns_{suffix_for(slot['label'])}.json").write_text(
            json.dumps(bundle, indent=2) + "\n")
        total_written += 1

    all_bundle = nonzero(campaigns[m][side][si]
                  for si in range(len(slots)) for m in market_order for side in ("supply", "borrow"))
    _write_groups(output_dir, "all_campaigns", all_bundle_by_slot(campaigns, market_order, slots), slots,
                  flat=all_bundle)

    # --- schedule.json (drives plot_gantt.py) -----------------------------
    schedule_out = []
    for si, slot in enumerate(slots):
        slot_total = sum(op[m][side][si] for m in market_order for side in ("supply", "borrow"))
        schedule_out.append({
            "label": slot["label"], "start": slot["start"], "end": slot["end"],
            "days": (slot["end"] - slot["start"]) / DAY, "total_op": float(slot_total),
        })
    (output_dir / "schedule.json").write_text(json.dumps(schedule_out, indent=2) + "\n")

    # --- market_breakdown.json (drives plot_markets.py) -------------------
    breakdown = {
        "markets": market_order,
        "epochs": [
            {
                "label": slot["label"], "start": slot["start"], "end": slot["end"],
                "days": (slot["end"] - slot["start"]) / DAY,
                "op": {m: {"supply": float(op[m]["supply"][si]),
                           "borrow": float(op[m]["borrow"][si])}
                       for m in market_order},
            }
            for si, slot in enumerate(slots)
        ],
    }
    (output_dir / "market_breakdown.json").write_text(json.dumps(breakdown, indent=2) + "\n")

    # --- report ------------------------------------------------------------
    report_rows = [{
        "market": m,
        "supply": sum(op[m]["supply"]),
        "borrow": sum(op[m]["borrow"]),
    } for m in market_order]

    final_total = sum(op[m][side][i] for m in market_order for side in ("supply", "borrow")
                      for i in range(len(slots)))
    leftover_info = ({"amount": leftover, "budget": budget_total,
                      "pool": TAPER_POOL, "trim": pool_trim, "final": final_total}
                     if leftover_scale is not None else None)
    _write_report(output_dir, report_rows, op, market_order, slots, token_decimals,
                  adjustments=adjustments, rebalance_log=rebalance_log,
                  taper_floor_log=taper_floor_log, leftover_info=leftover_info)

    # --- console summary ---------------------------------------------------
    print("\nCumulative OP spend after each slot:")
    running = Decimal(0)
    for si, slot in enumerate(slots):
        slot_total = sum(op[m][side][si] for m in market_order for side in ("supply", "borrow"))
        running += slot_total
        print(f"  Epoch {slot['label']:>3}: {running:>12,.2f} OP  (+{slot_total:,.2f})")
    print(f"\nDone — {total_written} campaign files + report.md in {output_dir.name}/")


def nonzero(campaigns) -> list[dict]:
    """Drop campaigns with a zero OP amount (e.g. epoch 10 supply at 0/100)."""
    return [c for c in campaigns if c["amount"] != "0"]


def all_bundle_by_slot(campaigns, market_order, slots) -> list[list[dict]]:
    """One bundle list per slot, for group writing."""
    return [nonzero(campaigns[m][side][si] for m in market_order for side in ("supply", "borrow"))
            for si in range(len(slots))]


def _write_groups(output_dir: Path, prefix: str, per_slot, slots, flat=None) -> None:
    """Write '<prefix>.json' (all slots flat) plus fixed slot groups.

    per_slot is either a flat list aligned 1:1 with slots (per-market/side case),
    or a list-of-bundles aligned with slots (cross-market case).
    """
    labels = [s["label"] for s in slots]
    idx = {lab: i for i, lab in enumerate(labels)}

    def collect(group_labels):
        out = []
        for lab in group_labels:
            item = per_slot[idx[lab]]
            out.extend(item if isinstance(item, list) else [item])
        return nonzero(out)

    # full flat list
    full = nonzero(flat if flat is not None else per_slot)
    (output_dir / f"{prefix}.json").write_text(json.dumps(full, indent=2) + "\n")

    groups = {
        "epoch1-3":     ["1", "2", "3"],
        "epoch4_1-4_2": ["4.1", "4.2"],
        "epoch5-6":     ["5", "6"],
        "epoch7-11":    ["7", "8", "9", "10", "11"],
    }
    for gsuffix, glabels in groups.items():
        (output_dir / f"{prefix}_{gsuffix}.json").write_text(
            json.dumps(collect(glabels), indent=2) + "\n")


# ----------------------------------------------------------------------------
def _run_test(config: dict, token_decimals: int) -> None:
    """Minimal single 8h epoch for one market — smoke test of template wiring."""
    epoch_hours = 8
    start = 1781697600
    end = start + epoch_hours * 3600
    amount = Decimal("7") * epoch_hours
    output_dir = ROOT / "output_test"
    output_dir.mkdir(exist_ok=True)
    for f in output_dir.glob("*.json"):
        f.unlink()
    print(f"*** TEST MODE: {epoch_hours}h epoch, {amount} OP/campaign, start {ts_human(start)} ***")

    wbtc_csv = next(p for p in sorted((ROOT / "csv").glob("*.csv")) if "WBTC_USDC" in p.name)
    for side in ("supply", "borrow"):
        tpl = load_json(ROOT / "templates" / f"{side}_template_WBTC_USDC.json")
        campaign = dict(tpl)
        for k, v in config.items():
            campaign.setdefault(k, v)
        campaign["startTimestamp"] = start
        campaign["endTimestamp"] = end
        campaign["amount"] = op_to_wei(amount, token_decimals)
        campaign = with_human_dates(campaign, start, end)
        (output_dir / f"WBTC_USDC_{side}_epoch1.json").write_text(json.dumps(campaign, indent=2) + "\n")
    print(f"Done — 2 test files in {output_dir.name}/")


# ----------------------------------------------------------------------------
def _write_report(output_dir, rows, op, market_order, slots, token_decimals,
                  adjustments=None, rebalance_log=None, taper_floor_log=None,
                  leftover_info=None) -> None:
    from datetime import date, timezone, timedelta
    CEST = timezone(timedelta(hours=2))

    grand_supply = sum(r["supply"] for r in rows)
    grand_borrow = sum(r["borrow"] for r in rows)
    grand_total = grand_supply + grand_borrow

    def fmt(v: Decimal) -> str:
        return f"{v:,.2f}"

    def fmt_dt(ts, tz) -> str:
        return datetime.fromtimestamp(ts, tz=tz).strftime("%d %b %Y %H:%M")

    # ----- Markets table (shared by both reports) -----
    def markets_table():
        out = [
            "## Markets",
            "",
            "| Market | Supply OP | Borrow OP | Total OP |",
            "|---|---:|---:|---:|",
        ]
        for r in rows:
            out.append(f"| {r['market']} | {fmt(r['supply'])} | {fmt(r['borrow'])} "
                       f"| {fmt(r['supply'] + r['borrow'])} |")
        out.append(f"| **Grand total** | **{fmt(grand_supply)}** | **{fmt(grand_borrow)}** "
                   f"| **{fmt(grand_total)}** |")
        return out

    col_headers = []
    for m in market_order:
        col_headers += [f"{m} Supply", f"{m} Borrow"]

    # ----- campaign_summary.md -----
    simple = [
        "# OP Rewards Campaign Summary",
        "",
        f"_Generated: {date.today()}_",
        "",
        *markets_table(),
        "",
        "## Epochs",
        "",
        "| Epoch | Days | Start (UTC) | Start (CEST) | " + " | ".join(col_headers)
        + " | Epoch Total | Cumulative |",
        "|" + "|".join(["---", "--:", "---", "---"] + ["---:"] * (len(col_headers) + 2)) + "|",
    ]
    cum = Decimal(0)
    for si, slot in enumerate(slots):
        vals = [op[m][side][si] for m in market_order for side in ("supply", "borrow")]
        ep_total = sum(vals)
        cum += ep_total
        simple.append(
            f"| Epoch {slot['label']} | {days_label(slot['end'] - slot['start'])} "
            f"| {fmt_dt(slot['start'], timezone.utc)} | {fmt_dt(slot['start'], CEST)} | "
            + " | ".join(fmt(v) for v in vals)
            + f" | {fmt(ep_total)} | {fmt(cum)} |"
        )
    (output_dir / "campaign_summary.md").write_text("\n".join(simple) + "\n")

    # ----- report.md (detailed) -----
    lines = [
        "# OP Rewards Campaign Report",
        "",
        f"_Generated: {date.today()}_",
        "",
        "Epoch 4 is an **8-day** window split into two **4-day** sub-epochs (4.1, 4.2);",
        "4.2 was extended by 1 hour, so epochs 5–11 start one day and one hour later than",
        "a uniform weekly cadence.",
        "",
        "Epochs **7–10** are a wind-down: each epoch's grand total is **2/3** of the previous",
        "epoch (anchored to epoch 6), and the supply/borrow split shifts across all markets",
        "80/20 (ep6) → 66/33 → 50/50 → 33/67 → **0/100** (ep10, borrow only). **Epoch 11**",
        "repeats epoch 10 (same total, 0/100). The taper deliberately does not spend the whole",
        "remaining budget; the surplus stays unallocated.",
        "",
        *markets_table(),
        "",
        "## Epochs",
        "",
        "| Epoch | Days | Start (UTC) | End (UTC) | Start (CEST) | " + " | ".join(col_headers)
        + " | Epoch Total | Cumulative |",
        "|" + "|".join(["---", "--:", "---", "---", "---"] + ["---:"] * (len(col_headers) + 2)) + "|",
    ]
    col_sums = [Decimal(0)] * len(col_headers)
    cumulative = Decimal(0)
    for si, slot in enumerate(slots):
        vals = [op[m][side][si] for m in market_order for side in ("supply", "borrow")]
        row_total = sum(vals)
        cumulative += row_total
        for j, v in enumerate(vals):
            col_sums[j] += v
        lines.append(
            f"| Epoch {slot['label']} | {days_label(slot['end'] - slot['start'])} "
            f"| {fmt_dt(slot['start'], timezone.utc)} | {fmt_dt(slot['end'], timezone.utc)} "
            f"| {fmt_dt(slot['start'], CEST)} | "
            + " | ".join(fmt(v) for v in vals)
            + f" | {fmt(row_total)} | {fmt(cumulative)} |"
        )
    grand = sum(col_sums)
    sum_cells = [f"**{fmt(v)}**" for v in col_sums] + [f"**{fmt(grand)}**", f"**{fmt(grand)}**"]
    lines.append("| **Sum** | | | | | " + " | ".join(sum_cells) + " |")

    lines += [
        "",
        "## Notes",
        "",
        f"- {len(rows)} markets × 2 sides × {len(slots)} slots (epoch 4 split into 4.1 + 4.2)",
        f"- Reward token decimals: {token_decimals}",
        "- Amounts are exact (computed with `decimal.Decimal`, no float rounding)",
    ]

    if adjustments:
        total_adj = sum(a["delta_op"] for a in adjustments)
        lines += [
            "",
            "## Merkl minimum floor adjustment",
            "",
            "_Merkl requires **1,176 OP/week** per campaign, pro-rated by actual elapsed duration_",
            "_(e.g. 679 OP for the 4-day-1-hour 4.2 sub-epoch). All `wstETH_WETH` borrow slots below_",
            "_the floor were topped up; the shortfall was deducted from `WBTC_USDC` borrow in the same_",
            "_slot so the grand total is unchanged._",
            "",
            "| Epoch | Floor | wstETH_WETH borrow (CSV) | Adjustment | Final | Deducted from WBTC_USDC borrow |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for a in adjustments:
            lines.append(
                f"| Epoch {a['label']} | {fmt(a['floor'])} | {fmt(a['original_op'])} "
                f"| +{fmt(a['delta_op'])} | **{fmt(a['floor'])}** | −{fmt(a['delta_op'])} |"
            )
        lines.append(f"| **Total** | | | **+{fmt(total_adj)}** | | **−{fmt(total_adj)}** |")

    if taper_floor_log:
        lines += [
            "",
            "## Merkl floor — wind-down epochs (7–10)",
            "",
            "_Every campaign must be ≥ **1,176 OP/week**. After the 2/3 taper some campaigns_",
            "_fell below the floor; each was lifted to 1,176 OP and the shortfall drawn_",
            "_proportionally from the headroom (amount above the floor) of the other campaigns_",
            "_in the same epoch, so no campaign drops below the floor and the epoch total is_",
            "_unchanged._",
            "",
            "| Epoch | Campaign lifted | Was | To (floor) | Redistributed |",
            "|---|---|---:|---:|---:|",
        ]
        for entry in taper_floor_log:
            for t in entry["topped"]:
                lines.append(
                    f"| Epoch {entry['label']} | {t['market']} {t['side']} "
                    f"| {fmt(t['original_op'])} | **{fmt(entry['floor'])}** | |"
                )
            lines.append(
                f"| Epoch {entry['label']} | _drawn from the rest_ | | | −{fmt(entry['deficit'])} |"
            )

    if leftover_info:
        lines += [
            "",
            "## Wind-down top-up & pool cap",
            "",
            f"_The 2/3 taper left **{fmt(leftover_info['amount'])} OP** of the "
            f"**{fmt(leftover_info['budget'])} OP** CSV grant unspent; that remainder was spread_",
            "_proportionally across the **6 borrow campaigns** of epochs 10 & 11 (3 markets ×_",
            "_2 epochs)._",
            "",
            f"_Epochs 7–11 are then capped at the actual remaining pool of "
            f"**{fmt(leftover_info['pool'])} OP**: the_",
            f"_**{fmt(leftover_info['trim'])} OP** overshoot (CSV rounding) was trimmed off "
            "**epoch 11** borrow only._",
            f"_Total allocated: **{fmt(leftover_info['final'])} OP**._",
        ]

    (output_dir / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
