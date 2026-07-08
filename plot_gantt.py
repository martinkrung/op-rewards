#!/usr/bin/env python3
"""Gantt chart + cumulative OP spend + wallet balance.

Driven by output/schedule.json (written by generate_campaigns.py), so it reflects
the real non-uniform timeline: epoch 4 split into 4.1/4.2 and epochs 5-8 shifted.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).parent
slots = json.loads((ROOT / "output" / "schedule.json").read_text())

labels = [s["label"] for s in slots]
totals = [s["total_op"] for s in slots]
starts = [datetime.fromtimestamp(s["start"], tz=timezone.utc) for s in slots]
ends   = [datetime.fromtimestamp(s["end"],   tz=timezone.utc) for s in slots]

origin  = starts[0]
x_total = (ends[-1] - origin).total_seconds() / 86400

def days(dt):
    return (dt - origin).total_seconds() / 86400

now   = datetime.now(tz=timezone.utc)
now_x = days(now)

COLOR_PAST   = "#6C8EBF"
COLOR_ACTIVE = "#82B366"
COLOR_FUTURE = "#B8D5A8"

# x-axis ticks: each slot start + final end
tick_x      = [days(s) for s in starts] + [days(ends[-1])]
tick_labels = [s.strftime("%-d %b") for s in starts] + [ends[-1].strftime("%-d %b")]

# ── wallet balance step data ─────────────────────────────────────
INITIAL_BALANCE = 100_000
idx3    = labels.index("3")                 # top-up happens mid epoch 3
topup_x = days(starts[idx3]) + 3.5

def build_balance(topup_amount):
    bx, by = [0], [INITIAL_BALANCE]
    balance = INITIAL_BALANCE
    for i, total in enumerate(totals):
        xs = days(starts[i])
        balance -= total
        bx += [xs, xs]; by += [by[-1], balance]
        if i == idx3:
            bx += [topup_x, topup_x]; by += [balance, balance + topup_amount]
            balance += topup_amount
        next_x = days(starts[i + 1]) if i + 1 < len(slots) else x_total
        bx.append(next_x); by.append(balance)
    if bx[-1] < x_total:
        bx.append(x_total); by.append(by[-1])
    return bx, by

bal_x,  bal_y  = build_balance(150_000)
bal2_x, bal2_y = build_balance(65_000)

# balance just before the top-up (= initial − cumulative spend through epoch 3)
pre_topup = INITIAL_BALANCE - sum(totals[: idx3 + 1])

# ── figure: 3 rows ───────────────────────────────────────────────
fig, (ax_gantt, ax_cum, ax_bal) = plt.subplots(
    3, 1, figsize=(14, 10),
    gridspec_kw={"height_ratios": [1, 2, 2]},
)
fig.suptitle("Curve OP Rewards — Epoch Schedule", fontsize=12, fontweight="bold", y=0.99)

def style_ax(ax):
    ax.set_xlim(0, x_total)
    ax.set_xticks(tick_x)
    ax.axvline(now_x, color="#D6543A", linewidth=1.8, linestyle="--", zorder=5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

# ── 1: Gantt ─────────────────────────────────────────────────────
BAR_Y, BAR_H = 0.35, 0.30
for i, (s, e, total, lab) in enumerate(zip(starts, ends, totals, labels)):
    color = COLOR_PAST if e <= now else COLOR_ACTIVE if s <= now else COLOR_FUTURE
    left, width = days(s), days(e) - days(s)
    ax_gantt.barh(BAR_Y, width, left=left, height=BAR_H,
                  color=color, edgecolor="white", linewidth=0.8)
    narrow = width < 5           # 4-day sub-epochs get a compact label
    ax_gantt.text(left + width / 2, BAR_Y,
                  (f"{lab}\n{total/1000:.1f}k" if narrow else f"Ep {lab}\n{total:,.0f} OP"),
                  ha="center", va="center",
                  fontsize=7 if narrow else 8.5, fontweight="bold", color="white")

style_ax(ax_gantt)
ax_gantt.set_ylim(0, 0.7)
ax_gantt.set_yticks([])
ax_gantt.set_xticklabels([])
ax_gantt.text(now_x + 0.3, 0.63, f"Now  {now.strftime('%-d %b %H:%M')} UTC",
              fontsize=7.5, color="#D6543A", va="top")
legend_handles = [mpatches.Patch(color=c, label=l)
                  for c, l in [(COLOR_PAST, "Past"), (COLOR_ACTIVE, "Active"), (COLOR_FUTURE, "Future")]]
ax_gantt.legend(handles=legend_handles, loc="upper right", fontsize=8, framealpha=0.8)
ax_gantt.spines["left"].set_visible(False)

# ── 2: Cumulative spend ──────────────────────────────────────────
cum = 0
step_x, step_y = [0], [0]
for i, total in enumerate(totals):
    x0 = days(starts[i]); cum += total
    step_x += [x0, x0]; step_y += [step_y[-1], cum]
step_x.append(x_total); step_y.append(cum)

past_x, past_y, fut_x, fut_y = [], [], [], []
for xi, yi in zip(step_x, step_y):
    (past_x if xi <= now_x else fut_x).append(xi)
    (past_y if xi <= now_x else fut_y).append(yi)
if past_x and fut_x:
    past_x.append(now_x); past_y.append(past_y[-1])
    fut_x.insert(0, now_x); fut_y.insert(0, past_y[-1])

ax_cum.plot(past_x, past_y, color=COLOR_PAST,   linewidth=2.2, label="Spent")
ax_cum.plot(fut_x,  fut_y,  color=COLOR_FUTURE, linewidth=2.2, linestyle="--", label="Planned")
ax_cum.fill_between(past_x, past_y, alpha=0.18, color=COLOR_PAST)
ax_cum.fill_between(fut_x,  fut_y,  alpha=0.12, color=COLOR_FUTURE)

cum2 = 0
for i, total in enumerate(totals):
    cum2 += total
    ax_cum.annotate(f"{cum2/1000:.1f}k", xy=(days(ends[i]), cum2),
                    xytext=(0, 6), textcoords="offset points",
                    ha="center", fontsize=7, color="#444")

style_ax(ax_cum)
ax_cum.set_xticklabels([])
ax_cum.set_ylabel("Cumulative OP", fontsize=9)
ax_cum.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
ax_cum.legend(loc="upper left", fontsize=8, framealpha=0.8)
ax_cum.grid(axis="y", linestyle=":", linewidth=0.6, alpha=0.6)

# ── 3: Wallet balance ────────────────────────────────────────────
COLOR_150 = "#82B366"   # green — 150k scenario
COLOR_65  = "#D6543A"   # red   — 65k scenario

def split_at_now(bx, by):
    px, py, fx, fy = [], [], [], []
    for xi, yi in zip(bx, by):
        (px if xi <= now_x else fx).append(xi)
        (py if xi <= now_x else fy).append(yi)
    if px and fx:
        px.append(now_x); py.append(py[-1])
        fx.insert(0, now_x); fy.insert(0, py[-1])
    return px, py, fx, fy

b_past_x, b_past_y, b150_fut_x, b150_fut_y = split_at_now(bal_x,  bal_y)
_,         _,        b65_fut_x,  b65_fut_y  = split_at_now(bal2_x, bal2_y)

ax_bal.plot(b_past_x, b_past_y, color=COLOR_PAST, linewidth=2.5, label="Balance (actual)", zorder=4)
ax_bal.fill_between(b_past_x, b_past_y, alpha=0.18, color=COLOR_PAST)
ax_bal.plot(b150_fut_x, b150_fut_y, color=COLOR_150, linewidth=2.0, linestyle="--", label="Scenario: +150k top-up", zorder=3)
ax_bal.fill_between(b150_fut_x, b150_fut_y, alpha=0.10, color=COLOR_150)
ax_bal.plot(b65_fut_x, b65_fut_y, color=COLOR_65, linewidth=2.0, linestyle="--", label="Scenario: +65k top-up", zorder=3)
ax_bal.fill_between(b65_fut_x, b65_fut_y, alpha=0.10, color=COLOR_65)

run_bal = INITIAL_BALANCE
for i, total in enumerate(totals):
    run_bal -= total
    xe = days(ends[i])
    if xe <= now_x:
        ax_bal.annotate(f"{run_bal/1000:.1f}k", xy=(xe, run_bal),
                        xytext=(0, 6), textcoords="offset points",
                        ha="center", fontsize=7, color="#444")

for topup_amt, color, label, y_off in [
    (150_000, COLOR_150, "+150k", -40_000),
    ( 65_000, COLOR_65,  "+65k",  -20_000),
]:
    post = pre_topup + topup_amt
    ax_bal.annotate("", xy=(topup_x, post), xytext=(topup_x, pre_topup),
                    arrowprops=dict(arrowstyle="->", color=color, lw=1.5))
    ax_bal.text(topup_x + 0.5, pre_topup + topup_amt * 0.5 + y_off,
                label, fontsize=8, color=color, va="center", fontweight="bold")

ax_bal.axhline(0, color="#888", linewidth=0.8, linestyle=":")
y_min = min(min(b65_fut_y), 0) * 1.15
y_max = max(max(b150_fut_y), max(b_past_y)) * 1.12
ax_bal.set_ylim(y_min, y_max)

style_ax(ax_bal)
ax_bal.set_xticklabels(tick_labels, fontsize=8)
ax_bal.set_ylabel("Wallet Balance (OP)", fontsize=9)
ax_bal.set_xlabel("Date (UTC)", fontsize=9)
ax_bal.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
ax_bal.legend(loc="upper right", fontsize=8, framealpha=0.8)
ax_bal.grid(axis="y", linestyle=":", linewidth=0.6, alpha=0.6)

plt.tight_layout(rect=[0, 0, 1, 0.98])
out = ROOT / "output" / "epoch_gantt.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
print(f"Saved: {out}")
