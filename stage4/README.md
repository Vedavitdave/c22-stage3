# C22 veNTUre Stage 4 — the C22 Behavioural Risk and Fade Decision Engine

**Campaigns 67–82 outcome seal: INTACT** — no outcome, summary, effect or statistic from them
has been viewed, retained, or used in any design decision. (One technical containment incident
is disclosed in protocol v1.1 §11: the frozen Stage 3 loader read those files into memory once,
with no analytical exposure. It is not accurate to say they were never loaded.) The seal is
closed in source. Vedavit locked the protocol at v1.3; the run is authorised only once every
pre-lock safeguard in that document has passed.

**Stage 5 has been removed. Stage 4 is the final competition submission.**

---

## Start here

| Read this | For |
|---|---|
| [`spec/C22_Stage4_Protocol_LOCKED_v1.3.md`](spec/C22_Stage4_Protocol_LOCKED_v1.3.md) | **the locked protocol** — rule, estimand, power on C22's sealed counts, the testing hierarchy, secondary test, walk-forward, verdict table, the unified engine, safety |
| [`evidence/Stage4_Canonical_Figures.md`](evidence/Stage4_Canonical_Figures.md) | **the governing numbers.** Every document quotes these; anything disagreeing is wrong |
| [`evidence/Stage4_Sealed_Metadata_Counts.md`](evidence/Stage4_Sealed_Metadata_Counts.md) | the Campaign 67–82 row/account counts, and exactly what was read to get them |
| [`spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md`](spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md) | the fragility gate, committed before its numbers existed |
| [`spec/C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md`](spec/C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md) | how the risk side will be judged on 67–82 |
| [`spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.2.md`](spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.2.md), [`…v1.1.md`](spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.1.md), [`…v1.0.md`](spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md) | superseded drafts, preserved as history |
| [`trials/C22_Stage4_Trials_Log.md`](trials/C22_Stage4_Trials_Log.md) | every configuration considered, including the rejected and the never-built |
| [`notebooks/C22_Stage4_Development_and_Preflight_EXECUTED.ipynb`](notebooks/) | the executed preflight, with charts and the leakage guards run inline |
| [`report/`](report/) | the scaffold for the two graded Stage 4 deliverables |

---

## The two deliverables

1. **A written report** — the Stage 1→4 journey, models explored, final validation,
   limitations, recommendations. Scaffold in [`report/`](report/).
2. **A runnable prototype** — the **C22 Behavioural Risk and Fade Decision Engine**:
   `python stage4/prototype/run_engine.py`. It produces one reason-coded decision row per
   trade and runs end to end today.

## The rule, in one sentence

> Fade a trade when, within the same campaign, the trader's most recent already-closed
> trade lost money **and** this ticket is more than **1.3×** the average size of their
> earlier tickets in that campaign.

12.15% of all development trades; 14.73% of the history-eligible ones.

**Primary estimand: lot-weighted** `Σ reverseProfit / Σ amount` — the dollars per lot C22's
book actually earns. **Hurdle exactly zero**: the $7/lot is already inside `reverseProfit`
and is never subtracted or required again.

**It is the only test that generates a PASS/FAIL.** The one-sided escalation slope is
pre-registered *supporting* evidence and cannot replace it; the escalation tiers carry no
verdict; the after-a-win result is a descriptive do-not-fade safety rule with no independent
verdict; the risk-prototype evaluation cannot touch the fade verdict either.

## The engine's fixed action matrix

| fade signal | risk tier | action | dev share |
|---|---|---|---|
| none | NORMAL / ELEVATED | NO_ACTION | 56.24% |
| none | HIGH / CRITICAL | MONITOR_ACCOUNT | 14.06% |
| candidate | NORMAL / ELEVATED | STANDARD_FADE_CANDIDATE | 0.63% |
| candidate | HIGH / CRITICAL | PRIORITY_FADE_CANDIDATE | 8.74% |
| >2.5× escalation | HIGH / CRITICAL | STRONGEST_ALERT | 2.77% |
| insufficient history | any | ABSTAIN_FROM_AUTOMATION | 17.55% |

The risk tier **cannot change the primary fade verdict** and the engine emits **no profit
statistic** — both enforced in code and tested. Read honestly: the risk score and the fade
gate share inputs, so PRIORITY is common and STANDARD rare, and PRIORITY is not an
independent second opinion. The row carrying genuinely new information is **MONITOR_ACCOUNT**.

## What changed from Stage 3, and why

| | Stage 3 | Stage 4 v1.1 |
|---|---|---|
| Signal | reconstructed SL/TP habit geometry (X1) | loss-state size escalation — the signal C22 named |
| Estimand | equal-trade-weighted mean per-lot | **lot-weighted `Σ rP / Σ amount`** |
| Coverage | 2.29% (488 trades, **105 accounts**) | 12.15% (~2,471 trades, **~461 accounts**) |
| MDE @80% | **$229.11/lot** | **$27.93/lot** — 8.2× better |
| Power at $36/lot | ~7% | **94.9%** |
| Confirmatory family | four tests, Holm | one primary + one pre-registered secondary |
| Allow-list assertion | declared, never executed | **executed on every call**, 11 parametrised tests |
| Deliverable | validation only | validation **plus** a runnable decision engine |

## The honest headline before the run

**Development data does not show an edge at the locked threshold** (+6.58/lot lot-weighted,
95% CI [−5.96, +19.66], p = 0.3083). The **strongest** thing in the development data is on the side we are
not testing: fading escalation after a **win** lost **$17.56/lot** with an interval excluding
zero. C22 registered that as a do-not-fade result and directed no confirmatory test, so it
gets none.

Stage 4 is therefore a genuine test of the hypothesis C22 nominated — and, at **94.9% power**
against a $36/lot effect, a null result here would be informative rather than empty.

C22's sealed counts (31,498 trade rows, 500 unique accounts) are now incorporated. They moved
the projected MDE by **three cents per lot**, which is the cleanest possible demonstration
that power here is account-limited: the holdout carries ~50% more trades than a development
window and almost exactly the same number of accounts.

## Layout

```
spec/        the protocol, ready for lock
trials/      63-row trials log (csv + md)
code/        seal, loader, features, strategies, walk-forward, validation, power,
             the three run scripts, and the sealed holdout runner
code/tests/  217 tests: leakage, two clocks, seal and scope, determinism and verdict,
             walk-forward, v1.1 estimand and secondary test, the decision engine and its
             action matrix, the prototype, and equivalence with the audited Stage 3 code
notebooks/   the development and preflight notebook, clean and executed, plus its generator
prototype/   the unified decision engine, the breach-risk score, and their runners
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

python stage4/prototype/run_engine.py --trades-dir "$DEV" --market-file "$M1" \
       --artifact stage4/model/stage4_model_artifact.json --out-dir stage4/evidence

C22_TRADES_DIR="$DEV" python -m pytest stage4/code/tests -q      # 217 (216 pass, 1 skips on the dev view)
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
