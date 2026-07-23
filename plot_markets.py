#!/usr/bin/env python3
"""Per-market OP allocation over time, split by supply / borrow side.

Driven by output/market_breakdown.json (written by generate_campaigns.py).

Top panel : per-epoch OP — one stacked bar per market (supply bottom, borrow top),
            the three markets grouped side-by-side within each epoch's time window.
Bottom    : cumulative OP received by each market (supply + borrow) over time.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).parent
data = json.loads((ROOT / "output" / "market_breakdown.json").read_text())
markets = data["markets"]
epochs = data["epochs"]

# per-market colors; supply = full shade, borrow = light shade
COLORS = {
    "WBTC_USDC":   ("#1F4E79", "#8CB3DD"),
    "wstETH_USDC": ("#2E6B4F", "#8FCBA8"),
    "wstETH_WETH": ("#B5651D", "#E7B380"),
}
# any market not in the map falls back to a neutral grey pair
FALLBACK = ("#555555", "#AAAAAA")

starts = [datetime.fromtimestamp(e["start"], tz=timezone.utc) for e in epochs]
ends   = [datetime.fromtimestamp(e["end"],   tz=timezone.utc) for e in epochs]
origin = starts[0]
x_total = (ends[-1] - origin).total_seconds() / 86400


def days(dt):
    return (dt - origin).total_seconds() / 86400


now = datetime.now(tz=timezone.utc)
now_x = days(now)

tick_x = [days(s) for s in starts] + [days(ends[-1])]
tick_labels = [s.strftime("%-d %b") for s in starts] + [ends[-1].strftime("%-d %b")]

fig, (ax_bar, ax_cum) = plt.subplots(
    2, 1, figsize=(14, 9), gridspec_kw={"height_ratios": [3, 2]}, sharex=True)
fig.suptitle("Curve OP Rewards — OP per Market over Time (supply / borrow)",
             fontsize=12, fontweight="bold", y=0.98)


def style_ax(ax):
    ax.set_xlim(0, x_total)
    ax.set_xticks(tick_x)
    ax.axvline(now_x, color="#D6543A", linewidth=1.6, linestyle="--", zorder=1)
    ax.grid(axis="y", linestyle=":", linewidth=0.6, alpha=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))


# ── top: grouped stacked bars per epoch ──────────────────────────────
GAP = 0.82   # fraction of each market slot filled by its bar
for e, s, en in zip(epochs, starts, ends):
    left, width = days(s), days(en) - days(s)
    slot_w = width / len(markets)
    for k, m in enumerate(markets):
        sup = e["op"][m]["supply"]
        bor = e["op"][m]["borrow"]
        c_sup, c_bor = COLORS.get(m, FALLBACK)
        x = left + (k + 0.5) * slot_w
        bw = slot_w * GAP
        ax_bar.bar(x, sup, width=bw, color=c_sup, edgecolor="white", linewidth=0.3, zorder=3)
        ax_bar.bar(x, bor, width=bw, bottom=sup, color=c_bor, edgecolor="white",
                   linewidth=0.3, zorder=3)
    # epoch total label above the tallest bar in the group
    tallest = max(e["op"][m]["supply"] + e["op"][m]["borrow"] for m in markets)
    ax_bar.text(left + width / 2, tallest + 250, f"Ep {e['label']}",
                ha="center", va="bottom", fontsize=7, color="#666")

style_ax(ax_bar)
ax_bar.set_ylabel("OP per epoch", fontsize=9)
ax_bar.set_ylim(0, max(max(e["op"][m]["supply"] + e["op"][m]["borrow"] for m in markets)
                       for e in epochs) * 1.15)

# legend: market color + supply/borrow shade convention
market_handles = [mpatches.Patch(color=COLORS.get(m, FALLBACK)[0], label=m) for m in markets]
side_handles = [
    mpatches.Patch(facecolor="#666666", label="supply (dark)"),
    mpatches.Patch(facecolor="#BBBBBB", label="borrow (light)"),
]
leg1 = ax_bar.legend(handles=market_handles, loc="upper right", fontsize=8,
                     framealpha=0.85, title="Market")
ax_bar.add_artist(leg1)
ax_bar.legend(handles=side_handles, loc="upper left", fontsize=8, framealpha=0.85)
ax_bar.text(now_x + 0.3, ax_bar.get_ylim()[1] * 0.90,
            f"Now  {now.strftime('%-d %b %H:%M')} UTC", fontsize=7.5,
            color="#D6543A", va="top")

# ── bottom: cumulative OP per market ─────────────────────────────────
for m in markets:
    c_sup, _ = COLORS.get(m, FALLBACK)
    cx, cy = [0.0], [0.0]
    cum = 0.0
    for e, s in zip(epochs, starts):
        cum += e["op"][m]["supply"] + e["op"][m]["borrow"]
        xs = days(s)
        cx += [xs, xs]; cy += [cy[-1], cy[-1]]        # hold, then rise at epoch start
        cx.append(xs); cy.append(cum)
    cx.append(x_total); cy.append(cum)
    ax_cum.plot(cx, cy, color=c_sup, linewidth=2.2, label=m, zorder=3)
    ax_cum.fill_between(cx, cy, alpha=0.10, color=c_sup)
    ax_cum.annotate(f"{cum/1000:.1f}k", xy=(x_total, cum), xytext=(4, 0),
                    textcoords="offset points", ha="left", va="center",
                    fontsize=7.5, color=c_sup, fontweight="bold")

style_ax(ax_cum)
ax_cum.set_xticklabels(tick_labels, fontsize=8)
ax_cum.set_ylabel("Cumulative OP", fontsize=9)
ax_cum.set_xlabel("Date (UTC)", fontsize=9)
ax_cum.legend(loc="upper left", fontsize=8, framealpha=0.85, title="Market total")

plt.tight_layout(rect=[0, 0, 1, 0.97])
out = ROOT / "output" / "market_op.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
print(f"Saved: {out}")
