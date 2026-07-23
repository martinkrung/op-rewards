# OP Rewards Campaign Report

_Generated: 2026-07-23_

Epoch 4 is an **8-day** window split into two **4-day** sub-epochs (4.1, 4.2);
4.2 was extended by 1 hour, so epochs 5–10 start one day and one hour later than
a uniform weekly cadence.

Epochs **7–10** are a wind-down: each epoch's grand total is **2/3** of the previous
epoch (anchored to epoch 6), and the supply/borrow split shifts across all markets
80/20 (ep6) → 66/33 → 50/50 → 33/67 → **0/100** (ep10, borrow only). The 2/3 chain
deliberately does not spend the whole remaining budget; the surplus stays unallocated.

## Markets

| Market | Supply OP | Borrow OP | Total OP |
|---|---:|---:|---:|
| WBTC_USDC | 82,191.21 | 33,632.64 | 115,823.85 |
| wstETH_USDC | 59,828.97 | 21,090.05 | 80,919.02 |
| wstETH_WETH | 33,679.27 | 12,035.80 | 45,715.07 |
| **Grand total** | **175,699.44** | **66,758.49** | **242,457.93** |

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
| Epoch 9 | 7 | 13 Aug 2026 20:00 | 20 Aug 2026 20:00 | 13 Aug 2026 22:00 | 1,448.03 | 2,810.19 | 963.17 | 1,926.34 | 545.07 | 1,176.00 | 8,868.80 | 236,545.40 |
| Epoch 10 | 7 | 20 Aug 2026 20:00 | 27 Aug 2026 20:00 | 20 Aug 2026 22:00 | 0.00 | 2,810.19 | 0.00 | 1,926.34 | 0.00 | 1,176.00 | 5,912.53 | 242,457.93 |
| **Sum** | | | | | **82,191.21** | **33,632.64** | **59,828.97** | **21,090.05** | **33,679.27** | **12,035.80** | **242,457.93** | **242,457.93** |

## Notes

- 3 markets × 2 sides × 11 slots (epoch 4 split into 4.1 + 4.2)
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
| Epoch 9 | 1,176.00 | 1,090.13 | +85.87 | **1,176.00** | −85.87 |
| Epoch 10 | 1,176.00 | 1,090.13 | +85.87 | **1,176.00** | −85.87 |
| **Total** | | | **+4,176.93** | | **−4,176.93** |
