# Stage 3 — Post-Holdout Diagnostics Summary

**All diagnostics below are NON-CONFIRMATORY.** They are pre-declared in
`C22_Stage3_Validation_Spec_LOCKED_v1.9.md` (§5, §7, §8) and none of them can change, qualify,
rescue or reopen the locked findings. Reconciliation against the definitive confirmatory output
passed on every locked `k = 3` quantity.

Source: `C22_Stage3_PostHoldout_Diagnostics_EXECUTED.ipynb` /
`C22_Stage3_PostHoldout_Diagnostics_OUTPUT.txt`.

---

## 1. Descriptive baselines with account-clustered intervals (§8)

| Baseline | Effect/lot | 95% CI | Coverage n |
|---|---|---|---|
| Do nothing | 0.00 | [0.00, 0.00] | 0 (acts on zero trades by construction) |
| Fade everything, train ≤52 | −6.64 | [−20.05, +7.43] | 25,165 |
| Fade everything, eval 53–66 | −3.90 | [−14.21, +6.22] | 21,355 |

Bootstrap: B = 2,000, seed = 42, clustered by account. **Descriptive uncertainty only — no baseline
p-value, nothing added to Holm.**

## 2. Per-campaign effects and the pre-declared sign test (§8)

| Selector | Campaigns positive | Exact two-sided binomial p |
|---|---|---|
| C2_X1both | 7 / 14 | 1.0000 |
| C1_X1all | 8 / 14 | 0.7905 |
| C3_X5 | 10 / 14 | 0.1796 |

**The sign test is NON-CONFIRMATORY and excluded from Holm.** C2's verdict axis remains the
pre-declared ≥ 9/14 condition. Per-campaign effects are volatile in both directions (C2 ranges from
−276.45 to +227.25 per lot), which is what an underpowered selector looks like. Full table in
`Stage3_PerCampaign_Results.csv`.

## 3. Effect and coverage by `geometry_source` (§5 required diagnostic)

Evaluation tiers: `account` 9,475 · `same_campaign` 6,917 · `blended` 4,963 · **`cohort` 0 ·
`unavailable` 0.**

| Selector | same_campaign | blended | account |
|---|---|---|---|
| C2_X1both | n=336, −25.85 | n=100, +24.49 | n=52, +86.73 |
| C1_X1all | n=438, −20.37 | n=298, +21.49 | n=836, +23.03 |
| C3_X5 | n=683, +26.28 | n=367, +8.29 | n=133, +35.09 |

**No signal lives in a `cohort` tier — that tier has zero coverage — so none of these is a
cohort-level artefact.** C2's own-campaign tier, where the evidence is strongest, is the most
negative.

## 4. Shrinkage sensitivity, k ∈ {1, 3, 10} (§5 — robustness, never selection)

| k | C2_X1both | C1_X1all | C3_X5 |
|---|---|---|---|
| 1 (non-confirmatory) | +20.96 (n=744) | +15.82 (n=2,230) | +15.57 (n=1,226) |
| **3 (LOCKED)** | **−3.54 (n=488)** | **+10.65 (n=1,572)** | **+21.69 (n=1,183)** |
| 10 (non-confirmatory) | +16.45 (n=228) | +14.42 (n=734) | +11.87 (n=859) |

`k = 1` and `k = 10` may change diagnostic effects and coverage but **cannot change the locked
specification or verdict**. That C2 is positive at both off-values and negative at the locked value
illustrates how unstable this selector is at 2% coverage — it is a reason for caution, not a reason
to revisit a locked result.

## 5. Training versus holdout gap (§8)

| Selector | Train n | Train eff | Eval n | Eval eff | Gap |
|---|---|---|---|---|---|
| C2_X1both | 541 | +2.23 | 488 | −3.54 | −5.77 |
| C1_X1all | 2,306 | −10.75 | 1,572 | +10.65 | +21.40 |
| C3_X5 | 1,491 | −24.40 | 1,183 | +21.69 | +46.09 |

Signs flip between eras for all three. **P1 (training-only, n=686, +44.43/lot) is descriptive and
NOT validated** — it makes no holdout claim. **C4 is non-estimable**, so no comparison exists.

## 6. Coverage and MDE (§8)

| Selector | Eval n | % of eval | Accounts | MDE @80% |
|---|---|---|---|---|
| C2_X1both | 488 | 2.29% | 105 | **$229.11/lot** |
| C1_X1all | 1,572 | 7.36% | 185 | $110.71/lot |
| C3_X5 | 1,183 | 5.54% | 238 | $192.95/lot |
| C4_X7 | 0 | 0.00% | 0 | **undefined — NON-ESTIMABLE, not zero effect** |

The primary test could only have detected an edge of roughly **$229/lot**. Any true effect smaller
than that would have been invisible to this design. The null is therefore an *underpowered* null.

## 7. Historical cross-check — refit ≤49, evaluate 50–66 (§7)

| Selector | n | Effect/lot |
|---|---|---|
| C2_X1both | 537 | −23.57 |
| C1_X1all | 1,828 | +16.87 |
| C3_X5 | 1,409 | +18.14 |

Every parameter was refit on ≤49 first. **Labelled historical / non-confirmatory and forbidden from
affecting the locked verdict.** C2 is negative here too.

## 8. Prior-history counts and shrinkage weights (§5 publication requirement)

Computed over **all 21,355** evaluation rows, k = 3:

| Quantity | Mean | q10 / q25 / q50 / q75 / q90 |
|---|---|---|
| `n_prior_stops_campaign` | 3.056 | 0 / 0 / 1 / 4 / 9 |
| `n_prior_stops_account` | 35.684 | 13 / 21 / 32 / 47 / 61 |
| `w_campaign` | 0.289 | 0 / 0 / 0.25 / 0.571 / 0.75 |
| `w_account` | 0.897 | 0.812 / 0.875 / 0.914 / 0.940 / 0.953 |

44.4% of evaluation rows have **zero** same-campaign prior stops; 0% have zero account-level prior
stops. So the estimator leans heavily on the cross-campaign account tier — which is exactly why the
0.559 split-half reliability of a trader's median stop distance mattered.

## 9. D10 — truncation-test coverage of P1's `openDateTime` clock

P1's `prior_lot_mean` correctly uses the **open** clock (§2c); that is not in question. The
**truncation test** truncates by the **close** clock, so it cannot validly probe that path.

Affected training targets (same account, same campaign, prior opened earlier and closed at-or-after
the target): **8** where `closeDateTime == target.openDateTime`, **2** where `closeDateTime >
target.openDateTime`, **10 distinct targets** in union. **2 of them are P1-selected**
(idx 11942, 15941).

**The unresolved *prior row* is ineligible for close-clock quantities; the *current target* is not
thereby excluded and may still be P1-selected.** Reported as a test-coverage limitation. P1 and its
result are unchanged.

## 10. Compliance disclosures

**§5 publication gap.** The frozen confirmatory artefact emitted `geometry_source` but not
`n_prior_stops_campaign`, `n_prior_stops_account` or the shrinkage weights. The diagnostics
**diagnose** this; they do **not** retroactively cure it. **The shipped Stage 3 model emits all of
them on every prediction row.**

**§6 enforcement gap.** §6 requires two guards. The frozen artefact implemented only the truncation
test; `BANNED_CURRENT` was declared but never enforced at runtime. This is a **compliance /
test-enforcement gap and is NOT evidence that C2 leaked** — the current-row boundary was enforced
structurally and the self-row mutation guard (200/200) probes it directly. **The shipped model
implements the runtime column-allowlist assertion**, and it is covered by tests that fire on every
banned field.

---

## Standing results — unchanged by every diagnostic above

- **C2_X1both: FAIL** (final, locked).
- **C1_X1all:** reported on its own construct terms; no verdict, no economic floor.
- **C3_X5: directionally positive but unsupported.**
- **C4_X7: non-estimable;** original X7 remains **unsupported, not refuted**.
- **P1: training-only descriptive; NOT validated.**
- Holm family remains four members; the sign test is excluded from it.
