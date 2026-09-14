# Campaign 67–82 — fade test result (locked v1.3)

> **TEMPLATE. EMPTY ON PURPOSE.** Filled from `fade/Stage4_Holdout_Result.json`. The verdict
> is whatever the locked verdict table returns. It is not adjusted, re-read, or softened.

**Run:** ____ (UTC) · **artifact sha256:** ____ · **protocol:**
`stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md`

## Primary confirmatory result

| | |
|---|---:|
| rule | prior loss **and** size ratio > 1.3 |
| estimand | `sum(reverseProfit) / sum(amount)` |
| hurdle | exactly 0 |
| selected trades | ____ |
| accounts | ____ |
| coverage (all trades) | ____ |
| **effect per lot** | **____** |
| 95% CI | [____, ____] |
| p-value | ____ |
| campaigns positive | ____ / 16 (≥ 11 required) |
| MDE at 80% power | ____ |
| **VERDICT** | **____** |

## Secondary (pre-registered, one-sided, positive)

Slope per unit of log(size_ratio): ____ · 95% CI [____, ____] · one-sided p ____ ·
supported: ____

## Descriptive, no verdict

Escalation tiers: ____ · after-a-win escalation: ____ · equal-weighted comparability: ____

## Historical / descriptive only

`run_holdout.py` section 9 evaluates the **superseded** hand-built risk prototype that
Sentinel replaced. Its output is in `fade/FADE_STDOUT.txt`. **It is not a headline, carries no
verdict, and is not compared with Sentinel.**

## Reading a null

A null here is a null **at this design's power**. Report it as a failure to validate, never as
proof that no edge exists.
