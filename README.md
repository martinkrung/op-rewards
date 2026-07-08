# Merkl Campaign JSON Generator

Converts Curve lending market reward CSVs into merkl.xyz JSON campaign files.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) installed

## Quick start

```bash
# weekly campaigns (one JSON per epoch)
uv run generate_campaigns.py

# daily campaigns (linearly interpolated, one JSON per day)
uv run generate_campaigns_daily.py

# test run (12h epochs × 2, amounts ÷ 100, output → output_test/)
uv run generate_campaigns.py --test
```

## Output

```
output/
  WBTC_USDC_supply_epoch1.json   # supply side, epoch 1
  WBTC_USDC_borrow_epoch1.json   # borrow side, epoch 1
  ...
  WBTC_USDC_supply.json          # all epochs combined (array)
  WBTC_USDC_borrow.json
  wstETH_USDC_supply_epoch1.json
  ...
  wstETH_WETH_borrow_epoch8.json
  report.md                      # totals + per-epoch breakdown
```

Each campaign JSON is ready to POST to merkl.xyz:

```json
{
  "distributionChainId": 10,
  "computeChainId": 10,
  "campaignType": 189,
  "rewardToken": "0x4200000000000000000000000000000000000042",
  "amount": "6985400000000000000000",
  "startTimestamp": 1779264000,
  "startTimestamp_human": "2026-05-20 08:00 UTC",
  "endTimestamp": 1779868800,
  "endTimestamp_human": "2026-05-27 08:00 UTC",
  "controller": "0x506a8df38a8ca8f6b9e2bf3a7dbbba296cb7afd8",
  "url": "https://www.curve.finance/lend/optimism/markets/0x506a8df38a8ca8f6b9e2bf3a7dbbba296cb7afd8",
  "creator": "0x9f499A0B7c14393502207877B17E3748beaCd70F",
  "forwardingEnabled": true,
  "forwardingList": []
}
```

## Configuration

**`config.json`** — epoch scheduling and shared fields merged into every campaign output:

| Key | Example | Description |
|---|---|---|
| `epochStart` | `1779264000` | Unix timestamp for start of epoch 1 |
| `epochDuration` | `604800` | Epoch length in seconds (604800 = 7 days) |
| `epochCount` | `8` | Number of epochs |
| `rewardTokenDecimals` | `18` | OP token decimals |
| `creator` | `0x9f499...` | Wallet that signs the campaign txs |

Any extra keys in `config.json` (e.g. `creator`) are merged into every campaign output. Template fields take the same keys and will be overwritten by config values.

## Templates

Each market needs two templates in `templates/`:

```
templates/supply_template_WBTC_USDC.json
templates/borrow_template_WBTC_USDC.json
```

Supply template (`campaignType: 188`) targets the LP token:

```json
{
  "distributionChainId": 10,
  "campaignType": 188,
  "targetToken": "0xe27ffbd0c2ed60cdc03b6777de4ce684901ab961"
}
```

Borrow template (`campaignType: 189`) targets the controller. The URL is auto-built from `controller`:

```json
{
  "distributionChainId": 10,
  "campaignType": 189,
  "controller": "0x506a8df38a8ca8f6b9e2bf3a7dbbba296cb7afd8"
}
```

## CSVs

One CSV per market in `csv/`. Filename must match `- {MARKET} Lending Market.csv`.

The script auto-detects the data rows by finding the header row where column 0 is `"Epoch"` and there are `"OP"` columns. The first `"OP"` column is supply, the second is borrow:

```
Epoch | ... | OP    | ... | OP      | ...
1     | ... | 8,608 | ... | 6,985.4 | ...
2     | ... | 10,330| ... | 8,382.5 | ...
```

## Adding a new market

1. Drop the CSV into `csv/` — `lending markets on optimisme grant - {MARKET} Lending Market.csv`
2. Add `templates/supply_template_{MARKET}.json`
3. Add `templates/borrow_template_{MARKET}.json`
4. Run `uv run generate_campaigns.py`
