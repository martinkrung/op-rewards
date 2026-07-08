# OP Rewards Campaign Report

_Generated: 2026-06-18_

## Per-market summary

| Market | Supply OP | Borrow OP | Total OP |
|---|---:|---:|---:|
| WBTC_USDC | 62,501.40 | 57,258.68 | 119,760.08 |
| wstETH_USDC | 66,666.70 | 16,666.60 | 83,333.30 |
| wstETH_WETH | 37,500.10 | 9,408.00 | 46,908.10 |
| **Grand total** | **166,668.20** | **83,333.28** | **250,001.48** |

## Epoch detail

| Epoch | WBTC_USDC Supply | WBTC_USDC Borrow | wstETH_USDC Supply | wstETH_USDC Borrow | wstETH_WETH Supply | wstETH_WETH Borrow | Epoch Total | Cumulative |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Epoch 1 | 7,526.40 | 5,635.48 | 9,478.80 | 1,958.30 | 5,331.80 | 1,176.00 | 31,106.78 | 31,106.78 |
| Epoch 2 | 9,032.00 | 6,948.83 | 9,478.80 | 2,154.10 | 5,331.80 | 1,176.00 | 34,121.53 | 65,228.31 |
| Epoch 3 | 8,607.00 | 8,519.99 | 9,004.80 | 2,369.50 | 5,065.20 | 1,176.00 | 34,742.49 | 99,970.80 |
| Epoch 4 | 8,203.00 | 8,062.47 | 8,554.60 | 2,251.10 | 4,812.00 | 1,176.00 | 33,059.17 | 133,029.97 |
| Epoch 5 | 7,817.00 | 7,626.63 | 8,126.90 | 2,138.50 | 4,571.40 | 1,176.00 | 31,456.43 | 164,486.40 |
| Epoch 6 | 7,450.00 | 7,211.30 | 7,720.50 | 2,031.60 | 4,342.80 | 1,176.00 | 29,932.20 | 194,418.60 |
| Epoch 7 | 7,100.00 | 6,815.50 | 7,334.50 | 1,930.00 | 4,125.70 | 1,176.00 | 28,481.70 | 222,900.30 |
| Epoch 8 | 6,766.00 | 6,438.48 | 6,967.80 | 1,833.50 | 3,919.40 | 1,176.00 | 27,101.18 | 250,001.48 |
| **Sum** | **62,501.40** | **57,258.68** | **66,666.70** | **16,666.60** | **37,500.10** | **9,408.00** | **250,001.48** | **250,001.48** |

## Notes

- 3 markets × 2 sides × 8 epochs
- Reward token decimals: 18
- Amounts are exact (computed with `decimal.Decimal`, no float rounding)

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
