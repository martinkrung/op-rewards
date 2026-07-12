# OP Rewards Campaign Report

_Generated: 2026-07-12_

Epoch 4 is an **8-day** window split into two **4-day** sub-epochs (4.1, 4.2);
4.2 was extended by 1 hour, so epochs 5–8 start one day and one hour later than
a uniform weekly cadence.

## Markets

| Market | Supply OP | Borrow OP | Total OP |
|---|---:|---:|---:|
| WBTC_USDC | 92,664.96 | 26,920.12 | 119,585.08 |
| wstETH_USDC | 66,666.70 | 16,666.60 | 83,333.30 |
| wstETH_WETH | 37,500.10 | 9,583.00 | 47,083.10 |
| **Grand total** | **196,831.76** | **53,169.72** | **250,001.48** |

## Epochs

| Epoch | Days | Start (UTC) | End (UTC) | Start (CEST) | WBTC_USDC Supply | WBTC_USDC Borrow | wstETH_USDC Supply | wstETH_USDC Borrow | wstETH_WETH Supply | wstETH_WETH Borrow | Epoch Total | Cumulative |
|---|--:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Epoch 1 | 7 | 17 Jun 2026 19:00 | 24 Jun 2026 19:00 | 17 Jun 2026 21:00 | 7,526.40 | 5,635.48 | 9,478.80 | 1,958.30 | 5,331.80 | 1,176.00 | 31,106.78 | 31,106.78 |
| Epoch 2 | 7 | 24 Jun 2026 19:00 | 01 Jul 2026 19:00 | 24 Jun 2026 21:00 | 12,784.66 | 3,196.17 | 9,478.80 | 2,154.10 | 5,331.80 | 1,176.00 | 34,121.53 | 65,228.31 |
| Epoch 3 | 7 | 01 Jul 2026 19:00 | 08 Jul 2026 19:00 | 01 Jul 2026 21:00 | 13,701.59 | 3,425.40 | 9,004.80 | 2,369.50 | 5,065.20 | 1,176.00 | 34,742.49 | 99,970.80 |
| Epoch 4.1 | 4 | 08 Jul 2026 19:00 | 12 Jul 2026 19:00 | 08 Jul 2026 21:00 | 6,541.22 | 1,635.31 | 4,339.98 | 1,142.04 | 2,441.26 | 672.00 | 16,771.81 | 116,742.61 |
| Epoch 4.2 | 4+1h | 12 Jul 2026 19:00 | 16 Jul 2026 20:00 | 12 Jul 2026 21:00 | 6,331.15 | 1,582.79 | 4,214.62 | 1,109.06 | 2,370.74 | 679.00 | 16,287.36 | 133,029.97 |
| Epoch 5 | 7 | 16 Jul 2026 20:00 | 23 Jul 2026 20:00 | 16 Jul 2026 22:00 | 12,354.90 | 3,088.73 | 8,126.90 | 2,138.50 | 4,571.40 | 1,176.00 | 31,456.43 | 164,486.40 |
| Epoch 6 | 7 | 23 Jul 2026 20:00 | 30 Jul 2026 20:00 | 23 Jul 2026 22:00 | 11,729.04 | 2,932.26 | 7,720.50 | 2,031.60 | 4,342.80 | 1,176.00 | 29,932.20 | 194,418.60 |
| Epoch 7 | 7 | 30 Jul 2026 20:00 | 06 Aug 2026 20:00 | 30 Jul 2026 22:00 | 11,132.40 | 2,783.10 | 7,334.50 | 1,930.00 | 4,125.70 | 1,176.00 | 28,481.70 | 222,900.30 |
| Epoch 8 | 7 | 06 Aug 2026 20:00 | 13 Aug 2026 20:00 | 06 Aug 2026 22:00 | 10,563.58 | 2,640.90 | 6,967.80 | 1,833.50 | 3,919.40 | 1,176.00 | 27,101.18 | 250,001.48 |
| **Sum** | | | | | **92,664.96** | **26,920.12** | **66,666.70** | **16,666.60** | **37,500.10** | **9,583.00** | **250,001.48** | **250,001.48** |

## Notes

- 3 markets × 2 sides × 9 slots (epoch 4 split into 4.1 + 4.2)
- Reward token decimals: 18
- Amounts are exact (computed with `decimal.Decimal`, no float rounding)

## Merkl minimum floor adjustment

_Merkl requires **1,176 OP/week** per campaign, pro-rated by actual elapsed duration_
_(e.g. 679 OP for the 4-day-1-hour 4.2 sub-epoch). All `wstETH_WETH` borrow slots below_
_the floor were topped up; the shortfall was deducted from `WBTC_USDC` borrow in the same_
_slot so the grand total is unchanged._

| Epoch | Floor | wstETH_WETH borrow (CSV) | Adjustment | Final | Deducted from WBTC_USDC borrow |
|---|---:|---:|---:|---:|---:|
| Epoch 1 | 1,176.00 | 489.58 | +686.42 | **1,176.00** | −686.42 |
| Epoch 2 | 1,176.00 | 538.53 | +637.47 | **1,176.00** | −637.47 |
| Epoch 3 | 1,176.00 | 592.39 | +583.61 | **1,176.00** | −583.61 |
| Epoch 4.1 | 672.00 | 285.51 | +386.49 | **672.00** | −386.49 |
| Epoch 4.2 | 679.00 | 277.26 | +401.74 | **679.00** | −401.74 |
| Epoch 5 | 1,176.00 | 534.63 | +641.37 | **1,176.00** | −641.37 |
| Epoch 6 | 1,176.00 | 507.90 | +668.10 | **1,176.00** | −668.10 |
| Epoch 7 | 1,176.00 | 482.50 | +693.50 | **1,176.00** | −693.50 |
| Epoch 8 | 1,176.00 | 458.38 | +717.62 | **1,176.00** | −717.62 |
| **Total** | | | **+5,416.32** | | **−5,416.32** |
