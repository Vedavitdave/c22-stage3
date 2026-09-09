# Stage 2 — Feature Engineering · Final Submission

**C22 × NTU veNTUre** · Vedavit Amit Dave (Solo 7) · 7 August 2026

---

## Contents

| File | Description |
|---|---|
| `01_Stage2_Brief.docx` | The brief. Hypothesis, method, results across four pre-registered waves, failures, limitations, and what carries into Stage 3. Appendix covers Stage 1 corrections and confound tests. |
| `02_Data_Dictionary.xlsx` | 58 entries — one per engineered column: name, layer, meaning, behaviour captured, calculation, cold-start handling. |
| `03_Feature_Table.xlsx` | 46,520 trades × 84 columns (26 supplied by C22, 58 engineered). Frozen header, filters enabled. |
| `04_Feature_Table.csv.gz` | Machine-readable copy of the same table, values identical. |

### `Supporting/`

| File | Description |
|---|---|
| `Primary_Grid.xlsx` | Wave 1 — state-conditional behaviour, 8 pre-registered cells |
| `Wave2_Grid.xlsx` | Wave 2 — extensions of the state axis |
| `Wave3_Grid.xlsx` | Wave 3 — plan-quality markers, tested unconditionally |
| `Wave4_Grid.xlsx` | Wave 4 — orthogonality of the two classes |
| `Holdout_Results.xlsx` | Temporal holdout: campaigns 33–49 versus 50–66 |

### `Research/`

`Research_Bible.md` — the governing research design: evidence base, thesis, architecture,
mechanisms, pre-registered grid, engineering principles, validation plan, and a critical
self-review. Amendment 1 records the falsification of the original thesis and the move to
the two-class framework.

### `Code/`

| Module | Role |
|---|---|
| `config.py` | Every business constant in one place ($5,000 balance, $7/lot, rule thresholds) |
| `loader.py` | Raw campaign files → analysis panel; prefers the re-issued `.xlsx` for campaigns 41 and 66 |
| `features.py` | State and behavioural features (Waves 1–2 base) |
| `features_wave2.py`, `features_wave3.py` | State-axis extensions; plan-quality markers |
| `market_state.py` | Price path pooled from all accounts, for the Gate 0 confound test |
| `validation.py` | Per-lot metric, walk-forward harness, bootstrap CIs |
| `test_leakage.py` | Proves no feature can see the future |
| `test_dictionary.py` | Proves the dictionary documents every column, and only those |
| `run_grid.py` … `run_grid_w4.py` | Wave runners |
| `gate0.py`, `gate1_equity.py`, `holdout.py` | Confound tests and out-of-sample replication |

---

## Reproducing the results

```bash
cd Code
python run_stage2.py      # builds the feature table and runs the leakage test
python run_grid.py        # Wave 1
python run_grid_w2.py     # Wave 2
python run_grid_w3.py     # Wave 3
python run_grid_w4.py     # Wave 4
python holdout.py         # temporal holdout
python gate0.py           # market-state confound test
```

Requires `pandas`, `numpy`, `scipy`, `pyarrow`, `openpyxl`.

---

## Headline result

Fading every trade loses **−$48,012**. Two independent classes of signal — behaviour whose
meaning reverses with the trader's state, and structural defects in the trader's plan —
select roughly 45–49% of trades and return **+$108,829 out-of-sample**, against a Stage 1
hindsight ceiling of +$180,791.
