# Stage 2 Brief — Feature Engineering

**Two classes of fadeable behaviour: transient states whose meaning reverses with circumstance, and structural plan defects that are informative unconditionally**

C22 × NTU veNTUre · Vedavit Amit Dave (Solo 7) · 7 August 2026

---

## Hypothesis

Stage 1 showed fading everything loses money (−$48,012) — 96.2% of participant losses are
commission C22 already collects as the house — and that a trader's past fade-value does not
predict their future fade-value (ρ = −0.05). We kept `reverseProfit` as the target and
changed the predictor.

**Stage 2 opened with a single thesis: no behaviour is inherently worth fading; the same
action carries opposite information depending on the trader's situation.** This explains
the Stage 1 null rather than contradicting it — if a behaviour is worth +$35/lot in one
state and −$52/lot in another, any trader-level aggregate averages the opposing cells
toward zero.

**That thesis was confirmed, then partially falsified, and the falsification is the more
valuable result.** A second class of behaviour exists whose fade-value does *not* depend on
state. The final framework has two classes, established across four pre-registered waves.

## Method

Features split by availability: **state** features exist from a challenge's first trade;
**behavioural** features accumulate with history and are NaN until defined, published with
`n_prior`. Median 4 trades per challenge; 17.6% of trades have no history at all.

**Pre-trade discipline is proven, not asserted.** Every feature is computed as of
`openDateTime`; sequential features order by open time, never close time. We delete every
row opening at or after a target trade, recompute, and require an identical value:
**zero mismatches across all features tested.**

Measured in reverseProfit per lot (net of the $7/lot cost). Walk-forward by campaign; no
random splits. Bootstrap CIs (2,000 resamples). **Each wave was pre-registered separately
with its own Holm–Bonferroni correction** — later waves are never appended to an earlier
pre-registration, because that would reintroduce the forking paths the design exists to
prevent. Primary statistic is the interaction (Waves 1, 2, 4) or the main effect (Wave 3),
declared before testing in each case.

## Results

### Wave 1 — state-conditional behaviour (2/8 confirmed)

Position size ≥2.5× the trader's own prior average, split by the preceding outcome:

| Cell | n | Per-lot |
|---|---|---|
| Prior **win**, size ≥2.5× | 1,249 | **−$52.15** |
| Prior **loss**, size ≥2.5× | 1,403 | **+$35.83** |

Neither main effect is positive — the behaviour alone is significantly *harmful* to fade.
An $88/lot sign reversal from an identical action.

| Cell | Behaviour × State | Gap | 95% CI | Campaigns | Holm |
|---|---|---|---|---|---|
| **P1** | Sizing ≥2.5× × prior loss | +$87.98 | [24.93, 146.49] | 24/34 | ✅ |
| **P5** | No stop-loss × prior loss | +$33.88 | [12.01, 56.42] | 26/34 | ✅ |
| P3, P6, P7 | drawdown / near-breach / tempo | +28 to +61 | — | 23–24/34 | nominal |
| P2, P8 | loss streak; idea concentration | — | spans zero | — | null |

Two unrelated behaviours confirm the same state effect under correction.

### Wave 2 — extending the state axis (1/8 confirmed)

| Cell | Test | Result |
|---|---|---|
| **W4** | No take-profit × prior loss | **+$54.38** [34.64, 75.55] · **27/34** ✅ |
| W1 | Loss *magnitude* (≥2× own norm) | null (+4.34) |
| W2 | Loss *kind* (stop-out vs manual) | null (−23.52) |
| W3, W5–W8 | reversal, R:R×state, ruin, target, timing | null |

W4 is a third independent behaviour confirming prior-loss conditioning. Restricted to
trades that *do* carry a stop, the gap is still **+$70.63** — it is not P5 in disguise
(correlation 0.58, not 1).

**The loss state is binary.** Magnitude (W1), kind (W2) and streak (P2) are all null. Any
loss triggers the state; severity, manner and duration are irrelevant. Three independent
nulls converging is a substantive finding about the mechanism.

### Wave 3 — plan quality, tested unconditionally (6/8; 4 independent)

Wave 2's W5 showed adverse risk:reward was strongly fadeable after wins *and* losses —
a main effect, not an interaction. That contradicted the opening thesis, so we
pre-registered a wave around it.

| Cell | Selector | n (%) | Per-lot | Total | Campaigns |
|---|---|---|---|---|---|
| **X6** | Risk ≥1% of equity | 10,654 (22.9%) | +$55.97 | **+$71,244** | **30/34** |
| **X1** | Adverse R:R (stop further than target) | 2,970 (6.4%) | +$104.17 | +$40,624 | 28/34 |
| **X7** | Stop widened ≥1.5× own norm | 3,983 (8.6%) | +$73.76 | +$29,797 | 27/34 |
| **X2** | Extreme R:R (reward < half risk) | 826 (1.8%) | +$146.37 | +$15,537 | 28/34 |
| **X5** | Protection but no target | 3,191 (6.9%) | +$34.08 | +$12,847 | 23/34 |
| X4, X8 | target-only; round-number target | — | — | — | null |

Not a wide-stop artifact: holding stop distance fixed, the R:R ratio still separates in
**4/4** strata, and in regression the adverse flag carries t = 8.2 while raw stop distance
carries t = 0.1. Not redundant either — maximum pairwise Jaccard 0.28, and **four survive
jointly** (X1 t=2.69, X5 t=2.01, X6 t=4.26, X7 t=2.75).

*Reported as unconfirmed despite passing Holm:* **X3 (no plan at all)** — bootstrap
significance on n=17,747 but per-campaign consistency of 19/34 (p=0.61). Pooled-trade CIs
overstate precision when the effective sample is 34 campaigns.

### Wave 4 — are the classes orthogonal? (confirming null, 4/4)

| Cell | Behaviour × State | Gap | 95% CI | State-dependent? |
|---|---|---|---|---|
| Y1 | Risk ≥1% × prior loss | +18.98 | [−21.97, 59.48] | No |
| Y2 | Risk ≥1% × in drawdown | −25.30 | [−67.60, 15.74] | No |
| Y3 | Adverse R:R × in drawdown | −39.77 | [−116.04, 39.66] | No |
| Y4 | Stop widened × prior loss | −35.19 | [−100.65, 30.76] | No |

Plan-quality markers carry the same fade-value in every state — exactly what "structural,
not situational" predicts. The classes are **additive, not entangled**: in a joint model
`plan` t = 8.70, `state` t = 5.65, **`plan × state` t = 0.84**.

| Segment | n | Per-lot | Total |
|---|---|---|---|
| Plan-quality only | 11,250 | +$47.59 | +$57,344 |
| State-conditional only | 9,683 | +$18.51 | +$36,453 |
| Both | 967 | **+$138.44** | +$15,034 |
| **Neither** | 24,620 | **−$44.64** | **−$156,842** |

### Out-of-sample (campaigns 50–66 never used for identification)

| Selector | Early 33–49 | Late 50–66 |
|---|---|---|
| **X6 risk ≥1%** | +50.97 [12, 88] · 13/17 | **+59.67 [39, 81] · 17/17** |
| X7 stop widened | +49.11 [−5, 106] · 11/17 | **+94.44 [56, 134] · 16/17** |
| X1 adverse R:R | +145.10 [81, 210] · 15/17 | +74.80 [37, 111] · 13/17 |
| P1 sizing × loss | +114.80 [19, 215] · 12/17 | +65.41 [0.1, 133] · 12/17 |
| P5 no stop × loss | +36.09 [−1.5, 73] · 13/17 | +32.64 [8, 57] · 13/17 |

**Every state-conditional feature attenuates across halves; the plan-quality features
strengthen.** X6 hits 17 of 17 campaigns in the holdout.

| Half | Plan-quality | State-conditional | Either | Fade-all |
|---|---|---|---|---|
| Early 33–49 | +$23,094 | +$26,401 | **+$42,725** (44.9%) | −$32,877 |
| Late 50–66 | +$49,283 | +$25,085 | **+$66,104** (49.0%) | −$15,135 |

**+$108,829 combined, out-of-sample**, against −$48,012 for fading everything and a Stage 1
hindsight ceiling of +$180,791.

## What did not work

**Loss intensity, kind and streak (W1, W2, P2).** The state is binary — this closes the
state axis rather than merely failing.

**Trade concentration (P8), direction reversal (W3), risk-of-ruin sizing (W6), proximity to
target (W7), end-of-window timing (W8), round-number targets (X8), target-without-stop
(X4).** All null.

**Behavioural deviation as a standalone selector.** −$11.18/lot against a −$10.11
baseline — worse than naive absolute size. Deviation is a scaling, not a signal.

**Fitted thresholds.** Optimising the escalation threshold walk-forward returned **−$881**
where C22's rulebook value of 2.5× returned **+$6,539**. All thresholds here are exogenous.

## Limitations

Effective sample is **34 campaigns, not 46,520 trades**; per-campaign statistics are
reported throughout for this reason, and X3 is rejected on exactly that basis. **P1
attenuates 43% across halves** and under full equity controls `esc×loss` falls to t = 1.79
(Appendix B) — the state-conditional class is the weaker of the two. Part of the plan-quality
effect is mechanical: a wider stop permits a larger loss. We show the R:R *ratio* separates
independently of stop distance, but do not claim the mechanical component is zero. Two
queries remain outstanding with C22: hard breaches do not appear to terminate accounts in
this data, and we do not know whether `reverseProfit` reflects executable fills — which
matters most for X6, whose selected trades are the largest.

## Into Stage 3

1. **Two classes, modelled differently.** Plan-quality markers enter as main effects;
   state-conditional markers require interaction terms. Wave 4 shows no cross-terms needed.
2. **Plan quality is the stronger foundation** — larger effects, better campaign
   consistency, and it *strengthens* out-of-sample where the state-conditional class decays.
3. **Plan-quality features need no history**, so they cover the 17.6% of trades no
   behavioural feature can reach. This solves cold-start rather than accommodating it.
4. **Negative selection is the largest single lever.** 53% of trades carry −$44.64/lot.
   Excluding them, not selecting winners, is where most of fade-everything's loss lives.
5. **Rule design.** Traders risking ≥1% per trade and setting stops further than targets are
   systematically exploited. If C22's objective includes participant quality, position-risk
   and risk:reward constraints are the highest-leverage rule changes — and this is testable.

---

\newpage

# Appendix

## A · Stage 1 corrections carried over

**Cost sensitivity.** Fade P&L is linear in per-lot cost, so breakeven solves directly:
**$1.384/lot**. Fading everything breaks even only if C22's cost fell 80% below the
confirmed $7. `reverseProfit = −profit − amount×7` reproduces C22's column on **45,313 of
46,520 rows**. The Stage 1 conclusion holds with ~5× margin.

**Winsorized persistence.** The null holds at 5/95, 1/99 and 0.5/99.5 (ρ ≈ −0.05, CIs span
zero). The top 1% of trades are only **6.6%** of total |reverseProfit|. *Correction to the
Stage 1 memo:* fade-value's near-zero reliability is **irreducible noise across many
trades**, not distortion by a few large ones.

*Rebuilding from C22's re-issued campaign 41/66 files moves fade-everyone from −$47,918 to
−$48,012.*

## B · Confounds tested

**Market autocorrelation.** A prior loss also means the market moved against the trader; if
gold trends, a losing trader re-entering the same direction loses again — our pattern with
no psychology. We built a price path from the pooled fills of all 502 accounts (median 28s
between events). A prior loss does **not** predict market positioning: same-direction
re-entry 45.1% after a loss vs 48.9% after a win; trend alignment ~50% either way. The
interaction is positive in **6 of 6** volatility and trend strata, and the regression
coefficient moves from **81.80 to 81.97** when market return, volatility, trend alignment
and directional drift are added. The confound predicts concentration in against-trend
trades; the opposite holds ($155 with trend vs $30 against). **Cleared.**

**Equity level.** Prior loss and drawdown correlate by construction (ρ = 0.505). Jointly,
the equity interaction is null (t = −0.09) and `esc×loss` retains its magnitude
(81.8 → 77.5) — not an equity effect in disguise. **However** significance falls to
**t = 1.79** under full controls and the deepest-drawdown stratum reverses on 89
observations. A limitation, not a cleared check.

**Wide-stop mechanics.** Holding stop distance fixed in quartiles, adverse R:R still
separates in 4/4 strata (gaps $233, $96, $25, $94). In regression the adverse flag carries
t = 8.2 against raw stop distance at t = 0.1. Partially cleared — see Limitations.

## C · Deliverables

| Artifact | Contents |
|---|---|
| `feature_table.csv.gz` / `_w3.parquet` | 46,520 trades; 53 → 70+ columns across waves |
| `data_dictionary.csv` | 51 entries: name, layer, meaning, behaviour captured, calculation, cold-start |
| `primary_grid.csv` | Wave 1 — 8 pre-registered cells |
| `wave2_grid.csv` | Wave 2 — state-axis extensions |
| `wave3_grid.csv` | Wave 3 — plan quality, unconditional |
| `wave4_grid.csv` | Wave 4 — orthogonality test |
| `holdout_out_of_sample.csv` | Early/late replication |
| `c22_stage2/` | `config`, `loader`, `features`, `features_wave2/3`, `market_state`, `validation`, `test_leakage`, `run_grid`–`run_grid_w4`, `gate0`, `gate1_equity`, `holdout` |
| `C22_Research_Bible_v1.md` | Governing design, pre-registration, self-critique |
