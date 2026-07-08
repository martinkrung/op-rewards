# OP Rewards Campaign Report

_Generated: 2026-06-22_

## Per-market summary

| Market | Supply OP | Borrow OP | Total OP |
|---|---:|---:|---:|
| WBTC_USDC | 92,804.96 | 26,955.12 | 119,760.08 |
| wstETH_USDC | 66,666.70 | 16,666.60 | 83,333.30 |
| wstETH_WETH | 37,500.10 | 9,408.00 | 46,908.10 |
| **Grand total** | **196,971.76** | **53,029.72** | **250,001.48** |

## Epoch detail

| Epoch | WBTC_USDC Supply | WBTC_USDC Borrow | wstETH_USDC Supply | wstETH_USDC Borrow | wstETH_WETH Supply | wstETH_WETH Borrow | Epoch Total | Cumulative |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Epoch 1 | 7,526.40 | 5,635.48 | 9,478.80 | 1,958.30 | 5,331.80 | 1,176.00 | 31,106.78 | 31,106.78 |
| Epoch 2 | 12,784.66 | 3,196.17 | 9,478.80 | 2,154.10 | 5,331.80 | 1,176.00 | 34,121.53 | 65,228.31 |
| Epoch 3 | 13,701.59 | 3,425.40 | 9,004.80 | 2,369.50 | 5,065.20 | 1,176.00 | 34,742.49 | 99,970.80 |
| Epoch 4 | 13,012.38 | 3,253.09 | 8,554.60 | 2,251.10 | 4,812.00 | 1,176.00 | 33,059.17 | 133,029.97 |
| Epoch 5 | 12,354.90 | 3,088.73 | 8,126.90 | 2,138.50 | 4,571.40 | 1,176.00 | 31,456.43 | 164,486.40 |
| Epoch 6 | 11,729.04 | 2,932.26 | 7,720.50 | 2,031.60 | 4,342.80 | 1,176.00 | 29,932.20 | 194,418.60 |
| Epoch 7 | 11,132.40 | 2,783.10 | 7,334.50 | 1,930.00 | 4,125.70 | 1,176.00 | 28,481.70 | 222,900.30 |
| Epoch 8 | 10,563.58 | 2,640.90 | 6,967.80 | 1,833.50 | 3,919.40 | 1,176.00 | 27,101.18 | 250,001.48 |
| **Sum** | **92,804.96** | **26,955.12** | **66,666.70** | **16,666.60** | **37,500.10** | **9,408.00** | **250,001.48** | **250,001.48** |

## Notes

- 3 markets × 2 sides × 8 epochs
- Reward token decimals: 18
- Amounts are exact (computed with `decimal.Decimal`, no float rounding)

## WBTC_USDC supply/borrow rebalance (80/20)

_Epoch 1 is already paid and kept as-is. Epochs 2-8 are rebalanced to_
_**80% supply / 20% borrow** while keeping the per-epoch total unchanged._

| Epoch | Supply before | Supply after | Borrow before | Borrow after | Epoch total |
|---|---:|---:|---:|---:|---:|
| Epoch 2 | 9,032.00 | **12,784.66** | 6,948.83 | **3,196.17** | 15,980.83 |
| Epoch 3 | 8,607.00 | **13,701.59** | 8,519.99 | **3,425.40** | 17,126.99 |
| Epoch 4 | 8,203.00 | **13,012.38** | 8,062.47 | **3,253.09** | 16,265.47 |
| Epoch 5 | 7,817.00 | **12,354.90** | 7,626.63 | **3,088.73** | 15,443.63 |
| Epoch 6 | 7,450.00 | **11,729.04** | 7,211.30 | **2,932.26** | 14,661.30 |
| Epoch 7 | 7,100.00 | **11,132.40** | 6,815.50 | **2,783.10** | 13,915.50 |
| Epoch 8 | 6,766.00 | **10,563.58** | 6,438.48 | **2,640.90** | 13,204.48 |

## Merkl minimum floor adjustment

_Merkl requires a minimum of **1,176 OP per week** per campaign. All `wstETH_WETH` borrow_
_epochs below this threshold were topped up to 1,176 OP. The shortfall was deducted_
_from `WBTC_USDC` borrow in the same epoch so the grand total remains unchanged._

| Epoch | wstETH_WETH borrow (CSV) | Adjustment | wstETH_WETH borrow (final) | Deducted from WBTC_USDC borrow |
|---|---:|---:|---:|---:|
| Epoch 1 | 489.58 | +686.42 | **1,176.00** | −686.42 |
| Epoch 2 | 538.53 | +637.47 | **1,176.00** | −637.47 |
| Epoch 3 | 592.39 | +583.61 | **1,176.00** | −583.61 |
| Epoch 4 | 562.77 | +613.23 | **1,176.00** | −613.23 |
| Epoch 5 | 534.63 | +641.37 | **1,176.00** | −641.37 |
| Epoch 6 | 507.90 | +668.10 | **1,176.00** | −668.10 |
| Epoch 7 | 482.50 | +693.50 | **1,176.00** | −693.50 |
| Epoch 8 | 458.38 | +717.62 | **1,176.00** | −717.62 |
| **Total** | | **+5,241.32** | | **−5,241.32** |
