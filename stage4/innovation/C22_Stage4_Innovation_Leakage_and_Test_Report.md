# Innovation sprint — leakage and test report

**53 sprint safeguards pass.** The locked v1.3 suites still pass untouched: **216 passed,
1 skipped** (Stage 4) and **45 passed** (frozen Stage 3). Output in
`evidence/Sprint_Test_Output.txt`.

Reproduce: `C22_TRADES_DIR="$DEV" python -m pytest stage4/innovation/tests -q`.

---

## 1. Campaigns above 66 cannot be loaded

The sprint loads through `s4loader.load_development`, which resolves campaign → file and
applies the seal **before any file is opened**, then re-asserts on the loaded frame. Four
tests: the loader refuses `max_campaign=67`; the seal flag and `holdout_authorized()` are
both `False`; the loaded panel's max campaign is exactly 66; and every cached matrix stops
at 66. Every sprint script prints and asserts `max campaign == 66` on startup.

A fifth, structural test asserts that **no sprint script mentions `STAGE4_HOLDOUT_AUTHORIZED`
or `run_holdout` in executable code** — with strings, docstrings and comments stripped first,
because otherwise the check trips on its own test file. That trap cost a fix in v1.2 and was
anticipated here.

## 2. Banned current-trade fields cannot reach prediction

`assert_no_banned_column` is strict on **presence**, not use, and runs on every design matrix
the sprint builds. 17 parametrised tests, one per banned field: the close-time fields
(`closePrice`, `closeDateTime`, `durationSec`, `slPrice`, `tpPrice`), the P&L fields
(`profit`, `netProfit`, `commission`, `swap`, `reverseProfit`, `pl_per_lot`), the raw
identifiers (`ACCOUNT`, `EMAIL`, `IP ADDRESS`), and `n_prior_stops_account` — banned not for
future leakage but for **identity contamination**, per the User Data audit.

The whole `lbl_` prefix is refused too. Those columns exist so cohort constants can be fitted
over a training window of already-closed trades; a test proves they cannot reach a model.

## 3. A trade's own outcome cannot change its own prediction

Scrambling every outcome field that is an input to nothing — `reverseProfit`, `profit`,
`commission`, `swap`, `closePrice`, `durationSec` — leaves **every** state feature and
**every** habit statistic bit-identical (`assert_frame_equal`, not a tolerance).

The declared history inputs are a different matter and the report says so plainly. The rule
fades after a prior *closed loss*, so the `netProfit` of already-closed trades **is** the
rule's basis and scrambling it does and must move the selection. That distinction was
mis-stated once in the v1.3 evidence sweep and corrected (`S4-V13-LEAKCLAIM`); the sprint
inherits the corrected statement.

## 4. Deleting future campaigns changes nothing earlier

Truncating the panel at campaign 50 reproduces every earlier feature exactly. Separately,
scrambling `netProfit`, `reverseProfit`, `slPrice` and `tpPrice` **in campaigns above 55**
leaves every feature at or below 55 bit-identical. Both directions are tested because they
fail differently: the first catches a lookahead join, the second catches a global statistic
fitted over the whole panel.

## 5. Row order is canonical and deterministic

Shuffling the panel and re-applying the loader's canonical sort
(`accountId, campaign, openDateTime, closeDateTime`, mergesort) reproduces the habit
statistics exactly; repeat runs are identical.

The one-ULP boundary effect disclosed in locked v1.3 §14 concerns the strict `>` comparison
at exactly 1.3 and applies to the v1.3 baseline arm here too. It is disclosed, not fixed, for
the same reason: any fix would move the locked selection set.

## 6. Preprocessing uses training campaigns only

Three tests. Cohort habit constants depend only on the rows they are handed, and a wider
window demonstrably produces different constants — so something really is being fitted.
`fit_predict_fold`'s source must contain `Xtr.median(`, `Xtr.mean(`, `Xtr.std(` and must
**not** contain any `Xte.median(`, `Xte.mean(`, `Xte.std(` or `Xte.quantile(`, which is the
exact shape of the mistake that would silently fit a scaler on the scored campaign.

The habit pipeline is split deliberately: the per-trade **statistics** are fold-independent
and computed once, while the **cohort constant** is fold-dependent and re-fitted every fold.
A test asserts that split holds, because it is what makes a fast walk-forward safe rather
than merely fast.

## 7. Archetypes are fitted on prior campaigns only

`fit_assign` must call `km.predict` on the test fold and must never fit on it. Cluster ids are
ordered by `b_lot_mean` — an **input** — and a test asserts the ordering code mentions no
outcome word at all (`reverse`, `profit`, `breach`). `reverseProfit` is not in `ARCH_FEATURES`
and a test asserts no archetype feature name contains it.

## 8. The Model A prediction used by Model C is out-of-sample

Three tests. Model C must read `model_a_wf_keyed.pkl` — the walk-forward output, which is by
construction produced by a model trained on campaigns strictly earlier than the one scored —
and must **not** call `MA.fit_predict_fold` itself. The cached walk-forward's first campaign
equals `33 + MIN_TRAIN_CAMPAIGNS`, so no row's risk value can come from a model that saw it.
And Model C trains only on rows that *have* an out-of-sample risk value, which is why its
window is campaigns 43–66 rather than 38–66. Paying five campaigns for that guarantee is the
correct trade and is reported rather than hidden.

## 9. No raw account identifier is committed

A test walks every **tracked** file under `stage4/innovation/` and fails on any `D#<digits>`
match. Account-keyed walk-forward frames live in `$HOME/c22_sprint_cache`, outside the
repository, and a test asserts that directory is not inside it. The User Data audit hashes
`ACCOUNT`, `EMAIL` and `IP ADDRESS` on read with a salted SHA-256 and never writes a raw value.

## 10. Locked v1.3 is byte-identical

Thirteen parametrised tests compare `git hash-object` of each locked file against
`git rev-parse 0251f76:<path>` — the protocol, the runner, the seal, the validator, the
walk-forward, the strategy, the features, the config, the loader, the model artifact, the
breach score, its frozen constants, and the decision engine. All thirteen match.

## 11. The sprint scores the same target the incumbent is scored against

`sprint_features.breach_proxy_label` is asserted equal, row for row, to
`prototype/breach_score.breach_proxy_label` on the full development panel. Without this the
trained model could have beaten the hand score by quietly scoring an easier label.

---

## What is *not* claimed

- The breach label is a **proxy** — realised close-to-close equity below \$4,800 — and not the
  platform's breach event. Every risk number inherits that caveat.
- The archetypes are **trader states within a campaign**, not persistent trader types. The
  data cannot support the stronger claim (see the User Data audit).
- Nothing here has been validated on fresh data. Campaigns 67–82 remain sealed, and the one
  confirmatory test is still unspent.

---

## Correction, recorded rather than rewritten

The first write-up of this sprint said the trained risk model was ahead "in 28 of 29
walk-forward campaigns". Checking the claim instead of eyeballing the chart gives **29 of 29**
— but the smallest margin is **0.0014** (campaign 63), which is a dead heat and not a win.

The error was in the cautious direction, which is the easier kind to leave alone. It is
corrected here and in the decision document, the business recommendation, the worklog and the
trials log, and the original commit message is left as written. Reproduce the count from
`$C22_SPRINT_CACHE/model_a_wf_keyed.pkl`.
