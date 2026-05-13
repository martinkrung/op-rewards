import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).parent
OUTPUT = ROOT / "output"
PLOTS = ROOT / "plots"

MARKETS = ["WBTC_USDC", "wstETH_USDC", "wstETH_WETH"]


def load_epochs(market: str, side: str) -> tuple[list[datetime], list[float]]:
    path = OUTPUT / f"{market}_{side}.json"
    data = json.loads(path.read_text())
    dates = [datetime.fromtimestamp(d["startTimestamp"], tz=timezone.utc) for d in data]
    amounts = [int(d["amount"]) / 10**18 for d in data]
    return dates, amounts


def main() -> None:
    PLOTS.mkdir(exist_ok=True)

    for market in MARKETS:
        supply_dates, supply_amounts = load_epochs(market, "supply")
        borrow_dates, borrow_amounts = load_epochs(market, "borrow")

        fig, (ax_supply, ax_borrow) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
        fig.suptitle(f"{market} — OP Rewards per Epoch", fontsize=14, fontweight="bold")

        ax_supply.plot(supply_dates, supply_amounts, color="steelblue", marker="o", linewidth=2)
        ax_supply.set_ylabel("OP (supply)", color="steelblue")
        ax_supply.tick_params(axis="y", labelcolor="steelblue")
        ax_supply.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
        ax_supply.grid(True, alpha=0.3)

        ax_borrow.plot(borrow_dates, borrow_amounts, color="seagreen", marker="o", linewidth=2)
        ax_borrow.set_ylabel("OP (borrow)", color="seagreen")
        ax_borrow.tick_params(axis="y", labelcolor="seagreen")
        ax_borrow.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
        ax_borrow.grid(True, alpha=0.3)

        ax_borrow.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax_borrow.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
        plt.setp(ax_borrow.xaxis.get_majorticklabels(), rotation=45, ha="right")

        fig.tight_layout()

        out_path = PLOTS / f"{market}.png"
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
