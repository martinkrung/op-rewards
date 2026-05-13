# specs.md — Merkl Campaign JSON Generator

## Goal

Convert CSV reward data into merkl.xyz JSON campaign files for Curve lending markets on Optimism.  
3 markets × 2 sides (supply/borrow) × 8 epochs = **48 output files**.

---

## Input Files

| File | Description |
|---|---|
| `config.json` | Scheduling/meta only: `epochStart`, `epochDuration`, `epochCount`, `rewardTokenDecimals` — none written to output |
| `csv/*.csv` | One per market; each contains 8 epoch rows with per-epoch OP amounts |
| `templates/supply_template_{MARKET}.json` | Supply template per market (campaignType 188, `targetToken`) |
| `templates/borrow_template_{MARKET}.json` | Borrow template per market (campaignType 189, `controller`) |

### Known markets

| Market | CSV filename fragment | Template prefix |
|---|---|---|
| WBTC_USDC | `- WBTC_USDC Lending Market.csv` | `*_WBTC_USDC.json` |
| wstETH_USDC | `- wstETH_USDC Lending Market.csv` | `*_wstETH_USDC.json` |
| wstETH_WETH | `- wstETH_WETH Lending Market.csv` | `*_wstETH_WETH.json` |

---

## Output Files

```
output/
  {MARKET}_supply_epoch{N}.json    # e.g. WBTC_USDC_supply_epoch1.json
  {MARKET}_borrow_epoch{N}.json    # e.g. wstETH_USDC_borrow_epoch3.json
```

---

## Script: `generate_campaigns.py`

### Stack
- No third-party dependencies (stdlib only: `csv`, `json`, `pathlib`, `re`)

### Logic

**1. Load config**
```python
config         = load_json("config.json")
epoch_start    = config.pop("epochStart")       # 1778706000 — not written to output
epoch_duration = config.pop("epochDuration")    # 604800 s
epoch_count    = config.pop("epochCount")       # 8
token_decimals = config.pop("rewardTokenDecimals")  # 18 — verified on-chain
```
All four keys are consumed by the script. Nothing from `config.json` is written to campaign output — templates carry all campaign fields.

**2. For each CSV in `csv/`**

Extract market name from filename:
```
"lending markets on optimisme grant - WBTC_USDC Lending Market.csv"
                                         ^^^^^^^^
```
Regex: `- (.+?) Lending Market\.csv`

**3. Parse CSV**

1. Use `csv.reader` (handles quoted multiline fields correctly)
2. Find header row: first row where `row[0].strip() == "Epoch"`
3. Find OP column indices: all columns where header cell strips to `"OP"` →
   - `supply_op_col` = first match
   - `borrow_op_col` = second match
4. Collect epoch rows: rows after the header where `row[0]` starts with a digit
5. Take exactly 8 rows (in order) — ignore epoch label text (duplicate "7 (July)" etc.)

**4. Convert OP amount to wei**

OP token (`0x4200000000000000000000000000000000000042`) has **18 decimals** — verified via `eth_call` to `decimals()` on Optimism mainnet. Decimals value is read from `config["rewardTokenDecimals"]` so it can be changed without touching the script.

```python
def to_wei(s: str, decimals: int) -> str:
    # "8,608.3" → "8608300000000000000000"  (for decimals=18)
    return str(int(float(s.replace(",", "")) * 10**decimals))
```

**5. Load templates**

```python
supply_tpl = load_json(f"templates/supply_template_{market}.json")
borrow_tpl = load_json(f"templates/borrow_template_{market}.json")
# Abort with a clear error if a template file is missing.
```

**6. Build campaign JSON for each epoch**

```python
for i, row in enumerate(epoch_rows):          # i = 0..7
    start_ts = epoch_start + i * epoch_duration
    end_ts   = epoch_start + (i + 1) * epoch_duration

    for side, template, op_col in [
        ("supply", supply_tpl, supply_op_col),
        ("borrow", borrow_tpl, borrow_op_col),
    ]:
        campaign = dict(template)
        # Set epoch-specific fields
        campaign["startTimestamp"] = start_ts
        campaign["endTimestamp"]   = end_ts
        campaign["amount"]         = to_wei(row[op_col], token_decimals)

        write_json(f"output/{market}_{side}_epoch{i+1}.json", campaign)
```

Note: nothing from `config.json` is written to campaign output. Templates are the sole source of all campaign fields; the script only injects `startTimestamp`, `endTimestamp`, and `amount`.

**7. Timestamp chaining**

End of epoch N = start of epoch N+1 (no gap; overlap is acceptable per merkl):
```
epoch 1: [start, start+604800)
epoch 2: [start+604800, start+1209600)
...
```

---

## Edge Cases

- OP amounts with commas and decimals: `"6,985.4"` → `6985400000000000000000`
- OP amounts without commas (small values): `489.58` → `489580000000000000000`
- CSV headers may span multiple lines (quoted newlines) — `csv.reader` handles this transparently
- Duplicate epoch labels (e.g. two "7 (July)" rows) — ignored; parse by row order only

---

## Pre-run Setup

Rename the existing generic borrow template to match the naming convention:
```
templates/borrow_template.json → templates/borrow_template_WBTC_USDC.json
```

Supply templates for wstETH_USDC and wstETH_WETH still need to be created.

---

## Verification

```bash
uv run generate_campaigns.py
ls output/ | wc -l   # expect 48

# Confirm epoch chaining: end of epoch 1 == start of epoch 2
python3 -c "
import json
e1 = json.load(open('output/WBTC_USDC_supply_epoch1.json'))
e2 = json.load(open('output/WBTC_USDC_supply_epoch2.json'))
assert e1['endTimestamp'] == e2['startTimestamp'], 'timestamp chain broken'
print('OK')
"
```

## Deliverables

- `generate_campaigns.py` — the generator script
- `config.json` — shared campaign config (already updated)
- `output/*.json` — 48 generated campaign files
- `README.md` — quick-start: prerequisites, how to run, how to add a new market

