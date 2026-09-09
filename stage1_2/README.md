# Stage 1 / Stage 2 background

Context only. **Everything here predates the leakage audit and is superseded by Stage 3.**

**[`FINDINGS.md`](FINDINGS.md) is the distilled version — read that first.** It carries every
significant Stage 1/2 result with the leakage verdict attached to each, and the temporal-holdout
table that should drive the Stage 4 power calculation.

| File | What it is |
|---|---|
| `C22_Research_Bible_v1.md` | The full Stage 1/2 research programme: the behaviour-in-state thesis, the loss-state cells, and the feature catalogue |
| `C22_Stage1_Memo.docx` | Stage 1 descriptive memo — the cohort loses money, ~96% of it commission |
| `C22_Stage2_Brief.md` / `.docx` | Stage 2 results as reported at the time, including the X1 headline |
| `C22_Stage2_Handoff_Brief.md` | Handoff notes into Stage 3 |

## Read these with the audit in mind

**8 of the 9 Stage 2 signals were inflated by close-time leakage** — they were built from
`slPrice` / `tpPrice`, which are only known once a trade has closed, and used as if known at
order time. The leakage-safe rebuild is Stage 3. Any effect size quoted in these documents is
**pre-audit** unless Stage 3 re-derived it.

## The exception, and why it matters

**P1 — size escalation >= 2.5x conditioned on a prior loss — uses no close-time geometry.**
It needs only `amount` (entry-time) and the prior trade's resolved outcome, so it survived the
audit as admissible. That is why the loss-state cells in the Research Bible
(**+$35.83 after a loss vs -$52.15 after a win**) are still live, why the Stage 3 feedback calls
this "the cleanest leak-safe conditioning signal in the cohort", and why it is the Stage 4
candidate. See `CONTEXT.md` sections 4 and 6.

Stage 3 re-estimated P1 leakage-safely on training campaigns only: **+$44.43/lot, n = 686,
CI [-16.83, +103.15]** — descriptive, outside the confirmatory family, **not validated**,
and therefore still clean to pre-register.

`stage2_submission/` is the curated Stage 2 deliverable as submitted: the pipeline code, the four
pre-registered wave grids, the temporal-holdout results, the data dictionary and the feature table.
The scratch working directory (`c22_stage2/`, with its caches and repeated grid runs) is
deliberately **not** included - only the finished artefacts.

Note `stage2_submission/Code/test_leakage.py`: it passed, and it still missed the close-time leak.
`FINDINGS.md` explains why.
