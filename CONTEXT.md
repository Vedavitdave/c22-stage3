# CONTEXT — read this before doing anything

For any assistant (Claude, GPT, other) or collaborator resuming this project cold.
Owner: Vedavit Dave. Project: C22 veNTUre 2026, Solo track, entry 7.

---

## 1. What happened, in order

- **Stage 1** — descriptive. The client cohort loses money; ~96% of the loss is commission,
  ~4% directional. Not a predictive claim.
- **Stage 2** — nine candidate "fade" signals reported, headline effect on X1.
- **Stage 2 audit (the pivot)** — **8 of 9 Stage 2 results were inflated by close-time
  leakage.** The signals were built from `slPrice`/`tpPrice`, which are only known once a
  trade has closed. They were being used as if known at order time.
- **Stage 3** — rebuild the signals as *pre-trade* habit geometry, pre-register a locked
  spec, and test it exactly once on a held-out set. This is what this repo contains.
- **Stage 3 outcome** — nothing validated. Reported as a negative result with a frozen
  `NO_ACTION` policy. See `results/Stage3_Validation_Results.md`.
- **Stage 4** — not started.

## 2. Locked. Do not silently change any of these.

Changing one invalidates the Stage 3 result and must be an explicit, logged decision.

| Thing | Value |
|---|---|
| Split | fit and freeze on campaigns **<= 52**; evaluate **53–66**, opened **once** |
| Estimand | equal-weighted mean of per-trade `reverseProfit / amount` |
| Hurdle | exactly **zero**. The $7/lot is already inside `reverseProfit`; never subtract it again |
| Uncertainty | percentile bootstrap **clustered by account**, B = 2,000, **seed 42** |
| Multiplicity | Holm–Bonferroni, alpha = 0.05, **family size exactly four** (C2, C1, C3, C4) |
| NaN handling | a non-estimable test **keeps its Holm slot**; it is not dropped |
| C4 threshold | `m̂ >= 1.5` |
| Shrinkage | empirical-Bayes on the log scale, **k = 3**, declared and never tuned |
| Shrinkage nesting | same-campaign → account → cohort |
| Policy | `decision` = `NO_ACTION` on every row; `fade_flag` always 0 |

### The two history clocks (the single most error-prone part)

- **Close clock** — geometry, C4 state, and P1's `prior_loss` use
  `prior.closeDateTime < current.openDateTime`.
- **Open clock** — P1's `prior_lot_mean` uses same-campaign
  `prior.openDateTime < current.openDateTime`.
- **Equal timestamps are excluded** from close-clock history. There is **no trade-ID tie-break** —
  an earlier version had one and it leaked.

### Field admissibility

- `openPrice` is an **immutable entry-time field** and is admissible as a current-trade field.
- Banned as current-trade predictors: `slPrice`, `tpPrice`, `closePrice`, `closeDateTime`,
  `durationSec`, `profit`, `netProfit`, `commission`, `swap`, `reverseProfit`, `pl_per_lot`.
- Those banned fields **may and must** appear in the raw input panel — they are needed as
  *historical* labels. The guard sits at the **scoring boundary**, which strips the panel to
  `ALLOWED_CURRENT_COLS` before current-trade features are built. The guard protects the
  boundary, not the input.

## 3. What the result does and does not mean

**Does:** the pre-registered leakage-safe reconstruction of X1 failed to reproduce the
Stage 2 headline. The negative-result route was taken openly.

**Does not:** it is **not** proof that no edge exists. MDE ≈ **$229/lot at 80% power** for the
primary test, whose eval coverage was only **2.29%** (488 trades). The C2 interval
[−66.84, +58.20] still admits smaller positive effects. Any write-up calling this
"no edge exists" is wrong; the correct phrasing is **failure to validate, underpowered**.

C4/X7 is **non-estimable, not refuted** — zero coverage means effect, CI and p are
*undefined*, not zero. Never report it as a null.

## 4. Stage 3 feedback (verbatim, as received)

> - Your locked-spec, one-look protocol is the template. Everyone should copy it.
> - The Stage 2 loss-state finding (same behaviour is +36/lot after a loss, -52 after a win)
>   is the cleanest leak-safe conditioning signal in the cohort.
> - The Stage 3 primary test failed because it couldn't pass: 2.3% coverage, MDE of $229/lot.
> - Re-scope to the loss-state size gate at 10-15% coverage. Compute the MDE first.
>   Keep everything else about the protocol.
> - Turn the habit-geometry reconstruction into a breach score. Those shrunken SL/TP habits
>   are exactly what a risk desk wants.
> - Actually run the runtime allow-list assertion in the confirmatory notebook.
>   It was declared and never executed.

**How to read this.** The protocol is endorsed and is to be carried into Stage 4 unchanged -
the failure was one of *design power*, not of method. Nothing in section 2 is reopened by this
feedback.

**Number reconciliation.** The feedback's "+36 / -52" is the Research Bible's
**+$35.83 after a loss vs -$52.15 after a win** (n = 1,403 / 1,249). See section 6.

**Feedback item 6 - the allow-list assertion.** Precise status, already documented in
`results/Stage3_Validation_Results.md` section Compliance: the **frozen confirmatory notebook**
declared the runtime column-allowlist assertion but never executed it; the **shipped `code/`
model does execute it and is covered by tests**. So this is a test-enforcement gap in the
*evidence artefact*, not evidence that C2 leaked - and the fix for Stage 4 is to make the
confirmatory notebook itself run the assertion, so that the guard is exercised where the
confirmatory claim is actually made.

## 5. Open items carried into Stage 4

1. **Act on the Stage 3 feedback (section 4).** Three concrete asks: re-scope to the
   loss-state size gate at 10-15% coverage with the MDE computed *first*; build the breach
   score out of the shrunken SL/TP habits; and make the confirmatory notebook actually
   execute the runtime allow-list assertion.
2. **Known test-coverage limitation.** The truncation guard truncates by the *close* clock, so
   it does not validly exercise P1's *open* clock. 10 training targets affected, 2 of them
   P1-selected. P1's result is unchanged. Disclosed, not fixed.
3. **Spec 5 gap in the frozen artefact.** It emitted `geometry_source` but not the prior-stop
   counts or shrinkage weights. Diagnosed post-hoc, deliberately not retro-fitted.
   The shipped model emits all of them.

## 6. The most promising Stage 4 direction

**Corroborated by the Stage 3 feedback (section 4), which names this as "the cleanest
leak-safe conditioning signal in the cohort".**

**The loss-state gate.** The same behaviour reverses sign depending on whether the trader's
immediately preceding trade lost. From the Stage 1/2 Research Bible
(`stage1_2/C22_Research_Bible_v1.md`), on campaigns 33-66:

| Behaviour | After a loss | After a win | Gap |
|---|---|---|---|
| **Size escalation >= 2.5x** | **+$35.83** (n=1,403) | **-$52.15** (n=1,249) | **$87.98** |
| No stop-loss | +$25.56 | -$8.32 | $33.88 |
| Fast re-entry (<60s) | +$1.15 | -$24.11 | $25.26 |
| Large absolute lot (top decile) | +$5.91 | -$4.60 | $10.52 |

24 of 34 campaigns show the reversal (sign test p = 0.024); mean per-campaign gap
$89.31, CI [$36.19, $144.00], excludes zero. **But the +$35.83 cell's own CI is
[-$4.04, +$73.90] and includes zero.**

**The effect is decaying, and the power calculation must use the decayed figure.**
Stage 2's own temporal holdout (`stage1_2/FINDINGS.md`) splits P1 across halves:
gap **+114.80** on campaigns 33-49, **+65.41** on 50-66 with the interval crossing zero
at [-0.40, 130.22]. Stage 3's leakage-safe training-only re-estimation continued the
drift at **+44.43**. Sizing Stage 4 off the headline +87.98 would repeat Stage 3's
mistake; plan against **+44 to +65/lot**.

**Why this survived the leakage audit while X1 did not:** the size-escalation gate uses only
`amount` (entry-time) and the prior trade's resolved outcome. It touches **no close-time SL/TP
geometry**, which is exactly what invalidated 8 of the 9 Stage 2 signals.

**What Stage 3 already established about it.** This gate is P1. Its leakage-safe, two-clock
re-estimation on training campaigns (<= 52) gave **+$44.43/lot, n = 686,
account-clustered CI [-16.83, +103.15]** - training-only descriptive, deliberately kept
**outside** the confirmatory family, and **NOT validated**. It consumed no correction budget,
so it is still clean to pre-register.

**Why it is the right Stage 4 candidate:**

- Coverage of roughly **10-15%**, versus C2's **2.29%**. Coverage is what made Stage 3
  underpowered, and it is the first thing to fix.
- **Compute power before opening anything.** C2's $229/lot MDE should have been known
  in advance, not discovered afterwards.
- Second idea: turn the habit-geometry model into a **breach-risk score** rather than a
  binary fade signal.

**Everything above is a hypothesis to be pre-registered, not a finding.** The Research Bible
figures are Stage 2-era descriptive cells on a differently scoped panel (38,355 trades there
vs 46,520 here); they are a reason to test, not a result. Promoting any of it without a fresh
pre-registration and a fresh holdout would repeat the exact error that produced the original
X1 headline.

## 7. Working rules that produced this result

Keep these for Stage 4 — they are why Stage 3 is defensible:

- Pre-register the spec and lock it **before** opening any evaluation data.
- Open the holdout **once**. No peeking, no refitting after seeing it.
- Fit and derive **every** quantity from training campaigns only.
- Do not introduce hypotheses after seeing results.
- Never silently change a scientific definition. Version the spec (this is why there are ten).
- Report non-estimable as non-estimable.

## 8. Data and confidentiality

`data/trades/` contains C22's proprietary client trade files, and
`results/Stage3_Model_Predictions.csv` is keyed by **real client account IDs**
(`D#1589378` form) with timestamps. **This repository is private and must remain private.**
Do not paste account-level rows into any external tool or chat. Aggregate results, the spec,
the code and the brief carry no client identifiers and are safe to discuss.
