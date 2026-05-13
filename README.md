# Merkl Campaign JSON Generator

Converts Curve lending market reward CSVs into merkl.xyz JSON campaign files.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) installed

## Usage

```bash
uv run generate_campaigns.py
```

Output files are written to `output/`:

```
output/WBTC_USDC_supply_epoch1.json
output/WBTC_USDC_borrow_epoch1.json
...
output/wstETH_WETH_borrow_epoch8.json
```

## Configuration

**`config.json`** — epoch scheduling only (not written to campaign output):

| Key | Description |
|---|---|
| `epochStart` | Unix timestamp for the start of epoch 1 |
| `epochDuration` | Epoch length in seconds (604800 = 7 days) |
| `epochCount` | Number of epochs (8) |
| `rewardTokenDecimals` | OP token decimals (18, verified on-chain) |

## Adding a new market

1. Drop the CSV into `csv/` — filename must match `- {MARKET} Lending Market.csv`
2. Add `templates/supply_template_{MARKET}.json`
3. Add `templates/borrow_template_{MARKET}.json`
4. Re-run `uv run generate_campaigns.py`
