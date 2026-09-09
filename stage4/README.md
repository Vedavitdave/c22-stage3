# C22 veNTUre Stage 4 — loss-state size gate and risk-desk prototype

**Campaigns 67–82 outcome seal: INTACT.** Nothing in this folder has read a row of the
Stage 4 evidence. The seal is closed in source and stays closed until Vedavit locks the
protocol and explicitly authorises the run.

---

## Start here

| Read this | For |
|---|---|
| [`spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md`](spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md) | the whole protocol: rule, threshold, power, walk-forward, verdict table, safety |
| [`trials/C22_Stage4_Trials_Log.md`](trials/C22_Stage4_Trials_Log.md) | every configuration considered, including the rejected and the never-built |
| [`notebooks/C22_Stage4_Development_and_Preflight_EXECUTED.ipynb`](notebooks/) | the executed preflight, with charts and the leakage guards run inline |
| [`report/`](report/) | the scaffold for the two graded Stage 4 deliverables |

---

## The rule, in one sentence

> Fade a trade when, within the same campaign, the trader's most recent already-closed
> trade lost money **and** this ticket is more than **1.3×** the average size of their
> earlier tickets in that campaign.

12.15% of all development trades; 14.73% of the history-eligible ones.

## What changed from Stage 3, and why

| | Stage 3 | Stage 4 |
|---|---|---|
| Signal | reconstructed SL/TP habit geometry (X1) | loss-state size escalation — the signal C22 named |
| Coverage | 2.29% (488 trades, **105 accounts**) | 12.15% (~2,471 trades, **~461 accounts**) |
| MDE @80% | **$229.11/lot** | **$41.79/lot** inference-matched ($69.19 on Stage 3's method) |
| Power at $36/lot | ~7% | **~67%** |
| Confirmatory family | four tests, Holm | **one** test |
| Allow-list assertion | declared, never executed | **executed on every call**, 11 parametrised tests |
| Deliverables | validation only | validation **plus** a risk-desk prototype |

Everything else — the estimand, the zero hurdle, the account-clustered bootstrap at
B = 2,000 seed 42, the two clocks, the NON-ESTIMABLE contract, the one-look discipline — is
carried over unchanged, because C22 said that part was right.

## The honest headline before the run

**Development data does not show an edge at the locked threshold** (+7.57/lot, 95% CI
[−10.34, +27.42]). It does show fade value rising monotonically with escalation, and being
*negative* in the band the locked rule mostly fires in. That shape is pre-registered as a
secondary readout so the holdout can answer it, rather than being discovered afterwards.

Stage 4 is therefore a genuine test of a hypothesis C22 nominated — not a confirmation of
something already seen. A well-powered, properly-run null on that hypothesis is a legitimate
and useful result.

---

## Layout

```
spec/        the protocol, ready for lock
trials/      38-row trials log (csv + md)
code/        seal, loader, features, strategies, walk-forward, validation, power,
             the three run scripts, and the sealed holdout runner
code/tests/  116 tests: leakage, two clocks, seal and scope, determinism and verdict,
             walk-forward, prototype, and equivalence with the audited Stage 3 code
notebooks/   the development and preflight notebook, clean and executed, plus its generator
prototype/   the risk-desk breach-risk score and its runner
model/       the frozen, hashed Stage 4 model artifact
evidence/    complete unedited run output, manifests, and the sealed-data inventory
report/      scaffold for the written report and the strategy/prototype deliverable
```

## Running it

The shared `User Trades` folder now contains campaigns 67–82, and the **frozen Stage 3
loader has no cutoff by default** — pointing Stage 3 code at that folder reads the sealed
campaigns into memory. Stage 4 work therefore runs against a development-only view:

```bash
DEV=$HOME/c22_devdata/trades      # symlinks to campaigns 33-66 only
M1="<.../M1 XAUUSD C33 to C82.csv>"

python stage4/code/run_calibration.py --trades-dir "$DEV" --market-file "$M1" \
       --out-dir stage4/evidence
python stage4/code/run_development.py  --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir stage4/evidence
python stage4/prototype/run_prototype.py --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir stage4/evidence

C22_TRADES_DIR="$DEV" python -m pytest stage4/code/tests -q      # 116 tests
```

`stage4/code/run_holdout.py` is the one-look run. It exits with status 2 and reads nothing
until **both** seal layers are opened — the source flag in `code/seal.py` *and* the
environment phrase. Neither alone is enough.

## Environment

Built and verified on Python 3.10.12, pandas 2.3.3, numpy 2.2.6, scipy 1.15.3. Stage 3 was
built on Python 3.11.15 / pandas 3.0.2 / numpy 2.4.4; **all 45 frozen Stage 3 tests, golden
counts included, reproduce exactly on this stack**, which is worth knowing — the Stage 4
features were proven identical to the Stage 3 definitions on the same run.

## Confidentiality

This repository is private and must stay private. `data/trades/` holds C22's proprietary
files and Stage 3's predictions are keyed by real account ids. **Nothing from campaigns
67–82, nothing from the User Data folder, and no account-keyed Stage 4 output is committed
here.** The prototype writes account-keyed scores only on explicit request, to a path
outside version control.
