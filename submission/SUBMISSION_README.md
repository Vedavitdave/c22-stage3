# C22 veNTUre — Stage 3 Submission (Vedavit Dave, Solo 7)

## 1. Result in one paragraph

None of the predeclared candidate signals was successfully validated. The primary leakage-safe X1
reconstruction (C2) failed to reproduce the original headline effect: on campaigns 53–66, opened
once, it returned **−3.54 per lot** with a 95% account-clustered interval of **[−66.84, +58.20]**
(raw p = 0.9110, Holm p = 1.0000, positive in 7 of 14 campaigns against a pre-declared ≥ 9/14
requirement). C1 carries no verdict; **C3 was directionally positive but statistically unsupported**;
**C4 was non-estimable** (zero coverage — effect, CI and p-value undefined, not zero) and the
original X7 remains **unsupported, not refuted**; **P1 remains training-only descriptive and is not
validated**. The C2 interval still permits some smaller positive effects, so this is a failure to
validate, **not** proof that no edge exists — the design's minimum detectable effect was about
**$229/lot** at 80% power. The frozen Stage 4 decision is therefore **`NO_ACTION` on every trade**:
the final operational policy abstains rather than deploy an unsupported edge.

## 2. Structure

```
README.md                        this file
STAGE3_COMPLIANCE_CHECKLIST.md   every official requirement -> exact artefact
MANIFEST_SHA256.txt              SHA-256 of every file in the submission
requirements.txt / python-version.txt
brief/     C22_Stage3_Brief.docx | .pdf        the 3-page brief
code/      model.py, run_model.py, reproduce_stage3.py, loader.py, config.py, tests/
model/     model_artifact.json                 frozen; fitted on campaigns <= 52 only
results/   backtest, per-campaign, geometry-source, power/coverage, predictions,
           Stage3_Validation_Results.md, Stage3_Diagnostics_Summary.md
trials/    C22_Stage3_Trials_Log.csv | .md
evidence/  locked spec, executed confirmatory notebook, executed diagnostics,
           unedited outputs, manifests, data inventory
```

## 3. Data is NOT included

The C22 trade data is proprietary and is deliberately excluded from this package. Every command
below takes the trades directory as an argument. Nothing here contains an absolute local path.

## 4. Required input schema

One row per trade, in campaign files named `Campaign <N> ... .csv` or `.xlsx` (campaigns **41 and 66
must be the re-issued `.xlsx`** — the `.csv` exports for those two mangled the ID columns):

| Column | Type | Used as |
|---|---|---|
| `accountId` | string | key (read as string; never numeric) |
| `openDateTime`, `closeDateTime` | datetime (UTC) | open = current-trade field; close = history eligibility only |
| `openPrice`, `slPrice`, `tpPrice` | float | **historical** habit labels only |
| `amount` | float | current-trade field (entry-time size) |
| `side` | BUY/SELL | current-trade field |
| `netProfit` | float | **prior** trade outcomes only |
| `reverseProfit` | float | evaluation target only — never a predictor |

`slPrice`, `tpPrice`, `closePrice`, `closeDateTime`, `durationSec`, `profit`, `netProfit`,
`commission`, `swap` and `reverseProfit` are **banned as current-trade predictors**.

**How the guard actually works.** The entry point accepts the full historical panel — banned fields
may exist in the raw input, and they must, because `slPrice`/`tpPrice`/`netProfit` are needed as
*historical* labels. The scoring boundary strips the panel to `ALLOWED_CURRENT_COLS` before
current-trade feature construction, and the runtime assertion then verifies that only the exact
allowlist reaches the predictor. The assertion guards the boundary, not the raw input panel.

## 5. Environment

- Python **3.11.15** (see `python-version.txt`)
- `pip install -r requirements.txt`

## 6. The three commands

**Regenerate every number** (~25 s):

```bash
python code/reproduce_stage3.py \
  --data-dir "/path/to/C22 x VeNTUre 2026/Datasets/User Trades" \
  --output-dir "./results"
```

**Score trades** (~20 s):

```bash
python code/run_model.py \
  --trades-dir "/path/to/C22 x VeNTUre 2026/Datasets/User Trades" \
  --output "./predictions.csv"
```

**Run all tests** (~15 s):

```bash
cd code && python -m pytest tests/ -q
```

Tests that need the proprietary data (source-scope resolution and golden reconciliation) are
skipped unless you point them at it:

```bash
export C22_TRADES_DIR="/path/to/C22 x VeNTUre 2026/Datasets/User Trades"
cd code && python -m pytest tests/ -q      # 45 passed
```

## 7. Expected outputs and golden counts

`reproduce_stage3.py` regenerates **six** files in `results/` byte-identically. The seventh, `Stage3_Diagnostics_Summary.md`, is a static evidence artefact summarising the separately executed post-holdout diagnostics notebook (`evidence/C22_Stage3_PostHoldout_Diagnostics_EXECUTED.ipynb`) and is not script output. Regenerating must reproduce these exactly —
any substantive mismatch is a hard stop:

| Quantity | Expected |
|---|---|
| Training mask counts | C2 **541** · C1 **2,306** · C3 **1,491** · C4 **0** · P1 **686** |
| Evaluation mask counts | C2 **488** · C1 **1,572** · C3 **1,183** · C4 **0** |
| Evaluation effects (per lot) | C2 **−3.54** · C1 **+10.65** · C3 **+21.69** |
| Evaluation `geometry_source` | account **9,475** · same_campaign **6,917** · blended **4,963** · cohort **0** · unavailable **0** |
| Prediction rows | **46,520**, one per trade, every `decision` = `NO_ACTION` |
| C2 MDE @80% | **$229.11/lot** |

The test suite (45 tests) asserts these directly.

## 8. Why the decision is NO_ACTION

No candidate survived the locked validation. Promoting C3 or P1 *after* seeing the holdout would be
post-hoc selection — the same error that produced the original X1 headline. The model still emits
C2/C1/C3/C4 flags in every output row, but **for monitoring and explainability only**; the `decision`
column is always `NO_ACTION` and `fade_flag` is always `0`. Monitoring flags must never be presented
as recommended actions.

The policy **equals the do-nothing baseline by construction and cannot be claimed to beat it**. It is
arithmetically better than fade-everything only because fade-everything is negative (−3.90/lot on
53–66). It therefore **does not beat both baselines** — reported openly, as the negative-result route
requires.

## 9. Limitations and the Stage 4 freeze

- **Underpowered.** MDE ≈ $229/lot for the primary test. Smaller true effects were undetectable.
- **Not a proof of zero.** The C2 interval admits smaller positive effects.
- **Two disclosed compliance gaps in the frozen confirmatory artefact:** it did not emit the §5
  prior-stop counts and shrinkage weights, and it did not execute the §6 runtime column-allowlist
  assertion. Both were diagnosed rather than retro-fixed. **This shipped model does both**, under test.
- **A test-coverage limitation:** the truncation guard truncates by the close clock and so does not
  validly exercise P1's open clock (10 training targets affected, 2 P1-selected). P1 is unchanged.
- **Frozen for Stage 4:** the code, `model_artifact.json`, all thresholds and constants, both history
  clock rules, and the `NO_ACTION` policy. Seed 42; deterministic; no fitted ML.
- **No claim of future profitability is made.** The frozen policy acts on zero trades, so its
  incremental fade P&L on unseen data is mechanically 0.00 with interval [0.00, 0.00] unless C22
  separately evaluates the monitoring flags.
