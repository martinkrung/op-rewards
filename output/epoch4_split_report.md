# OP Rewards — Epoch 4 Split (4.1 + 4.2)

_Generated: 2026-07-08_

Epoch 4 is an **8-day** window split into two **4-day** sub-epochs.
Budget cap **33,232 OP**; amounts taken from the CSV epoch-4 row as-is.
Amounts split with a gentle decay (4.2 below 4.1); wstETH_WETH borrow floored at the
pro-rated Merkl minimum (672 OP = 1,176 × 4/7); WBTC_USDC rebalanced 80/20.

## Sub-epochs

| Sub-epoch | Start (UTC) | End (UTC) | Start (CEST) | Days |
|---|---|---|---|--:|
| Epoch 4.1 | 08 Jul 2026 19:00 | 12 Jul 2026 19:00 | 08 Jul 2026 21:00 | 4 |
| Epoch 4.2 | 12 Jul 2026 19:00 | 16 Jul 2026 19:00 | 12 Jul 2026 21:00 | 4 |

## Amounts (OP)

| Sub-epoch | WBTC_USDC Supply | WBTC_USDC Borrow | wstETH_USDC Supply | wstETH_USDC Borrow | wstETH_WETH Supply | wstETH_WETH Borrow | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Epoch 4.1 | 6,541.22 | 1,635.31 | 4,339.98 | 1,142.04 | 2,441.26 | 672.00 | 16,771.81 |
| Epoch 4.2 | 6,336.75 | 1,584.19 | 4,214.62 | 1,109.06 | 2,370.74 | 672.00 | 16,287.36 |
| **Total** | **12,877.98** | **3,219.49** | **8,554.60** | **2,251.10** | **4,812.00** | **1,344.00** | **33,059.17** |

## Merkl minimum floor (pro-rated to 4 days)

_wstETH_WETH borrow floored to 672 OP per sub-epoch; shortfall deducted from WBTC_USDC borrow._

| Sub-epoch | wstETH_WETH borrow (split) | Adjustment | Final |
|---|---:|---:|---:|
| Epoch 4.1 | 285.51 | +386.49 | 672.00 |
| Epoch 4.2 | 277.26 | +394.74 | 672.00 |

## WBTC_USDC 80/20 rebalance

| Sub-epoch | Supply (before → after) | Borrow (before → after) | Market total |
|---|---|---|---:|
| Epoch 4.1 | 4,161.60 → 6,541.22 | 4,014.93 → 1,635.31 | 8,176.53 |
| Epoch 4.2 | 4,041.40 → 6,336.75 | 3,879.54 → 1,584.19 | 7,920.94 |
