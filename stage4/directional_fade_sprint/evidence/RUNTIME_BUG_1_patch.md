# Runtime bug 1 — repaired before any result existed

**Original failure** preserved verbatim in `RUNTIME_BUG_1_original_failure.txt`:

```
KeyError: 'n_prior_stops_campaign'
  df_features.py line 183 in build_behaviour_fold_independent
    d["n_prior_stops_campaign"] = stats["n_prior_stops_campaign"]
```

**Cause.** `sprint_features.within_campaign_habit_stats` returns the *sufficient statistic*
`n_st`. The feature name `n_prior_stops_campaign` is produced downstream by
`apply_cohort_habits`, which casts `n_st` to int. My fold-independent builder asked the
statistics frame for a name it never carries.

**Patch.** The column is attached in `attach_fold_habits` alongside the other four habit
columns, which is where it is actually produced.

**Why this cannot depend on outcomes.** It is a count of prior stop placements on trades
that closed strictly before the open. It is the same value in every fold; only its
*attachment point* moved. The run had not produced a single model prediction when it
failed — it died during feature construction, before any fit, any threshold and any
economic number. Nothing about the result could have informed this repair.

**Rerun.** The sprint was re-executed from the top after this patch. No other change was
made.
