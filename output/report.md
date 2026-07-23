# OP Rewards Campaign Report

_Generated: 2026-07-23_

Epoch 4 is an **8-day** window split into two **4-day** sub-epochs (4.1, 4.2);
4.2 was extended by 1 hour, so epochs 5–11 start one day and one hour later than
a uniform weekly cadence.

Epochs **7–10** are a wind-down: each epoch's grand total is **2/3** of the previous
epoch (anchored to epoch 6), and the supply/borrow split shifts across all markets
80/20 (ep6) → 66/33 → 50/50 → 33/67 → **0/100** (ep10, borrow only). **Epoch 11**
repeats epoch 10 (same total, 0/100). The taper deliberately does not spend the whole
remaining budget; the surplus stays unallocated.

## Markets

| Market | Supply OP | Borrow OP | Total OP |
|---|---:|---:|---:|
| WBTC_USDC | 82,098.99 | 36,779.97 | 118,878.96 |
| wstETH_USDC | 60,041.80 | 23,233.92 | 83,275.72 |
| wstETH_WETH | 34,310.20 | 13,536.11 | 47,846.31 |
| **Grand total** | **176,450.99** | **73,550.01** | **250,001.00** |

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
| Epoch 7 | 7 | 30 Jul 2026 20:00 | 06 Aug 2026 20:00 | 30 Jul 2026 22:00 | 6,516.13 | 3,258.07 | 4,334.27 | 2,167.13 | 2,452.80 | 1,226.40 | 19,954.80 | 214,373.40 |
| Epoch 8 | 7 | 06 Aug 2026 20:00 | 13 Aug 2026 20:00 | 06 Aug 2026 22:00 | 3,258.07 | 3,258.07 | 2,167.13 | 2,167.13 | 1,226.40 | 1,226.40 | 13,303.20 | 227,676.60 |
| Epoch 9 | 7 | 13 Aug 2026 20:00 | 20 Aug 2026 20:00 | 13 Aug 2026 22:00 | 1,355.82 | 2,312.99 | 1,176.00 | 1,671.99 | 1,176.00 | 1,176.00 | 8,868.80 | 236,545.40 |
| Epoch 10 | 7 | 20 Aug 2026 20:00 | 27 Aug 2026 20:00 | 20 Aug 2026 22:00 | 0.00 | 3,227.48 | 0.00 | 2,162.36 | 0.00 | 1,338.20 | 6,728.04 | 243,273.44 |
| Epoch 11 | 7 | 27 Aug 2026 20:00 | 03 Sep 2026 20:00 | 27 Aug 2026 22:00 | 0.00 | 3,227.25 | 0.00 | 2,162.21 | 0.00 | 1,338.11 | 6,727.56 | 250,001.00 |
| **Sum** | | | | | **82,098.99** | **36,779.97** | **60,041.80** | **23,233.92** | **34,310.20** | **13,536.11** | **250,001.00** | **250,001.00** |

## Notes

- 3 markets × 2 sides × 12 slots (epoch 4 split into 4.1 + 4.2)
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
| **Total** | | | **+4,005.20** | | **−4,005.20** |

## Merkl floor — wind-down epochs (7–10)

_Every campaign must be ≥ **1,176 OP/week**. After the 2/3 taper some campaigns_
_fell below the floor; each was lifted to 1,176 OP and the shortfall drawn_
_proportionally from the headroom (amount above the floor) of the other campaigns_
_in the same epoch, so no campaign drops below the floor and the epoch total is_
_unchanged._

| Epoch | Campaign lifted | Was | To (floor) | Redistributed |
|---|---|---:|---:|---:|
| Epoch 9 | wstETH_USDC supply | 963.17 | **1,176.00** | |
| Epoch 9 | wstETH_WETH supply | 545.07 | **1,176.00** | |
| Epoch 9 | wstETH_WETH borrow | 1,090.13 | **1,176.00** | |
| Epoch 9 | _drawn from the rest_ | | | −929.63 |
| Epoch 10 | wstETH_WETH borrow | 1,090.13 | **1,176.00** | |
| Epoch 10 | _drawn from the rest_ | | | −85.87 |
| Epoch 11 | wstETH_WETH borrow | 1,090.13 | **1,176.00** | |
| Epoch 11 | _drawn from the rest_ | | | −85.87 |

## Wind-down top-up & pool cap

_The 2/3 taper left **1,631.01 OP** of the **250,001.48 OP** CSV grant unspent; that remainder was spread_
_proportionally across the **6 borrow campaigns** of epochs 10 & 11 (3 markets ×_
_2 epochs)._

_Epochs 7–11 are then capped at the actual remaining pool of **55,582.40 OP**: the_
_**0.48 OP** overshoot (CSV rounding) was trimmed off **epoch 11** borrow only._
_Total allocated: **250,001.00 OP**._
