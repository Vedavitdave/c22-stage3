# Runtime bug 2 — repaired before any result existed

**Original failure** preserved verbatim in `RUNTIME_BUG_2_original_failure.txt`:

```
KeyError: 'prior_loss_x_log_size_ratio'
  run_directional_fade.py line 121
    * frame["prior_loss_x_log_size_ratio"])
```

**Cause.** The two predeclared F2 interactions multiply the out-of-sample Sentinel score by
one market-direction column (`extension_15m`) and one *behavioural* column
(`prior_loss_x_log_size_ratio`). After the cohort-habit leak fix, the behavioural block is
joined **per fold**, so that column does not exist on the shared frame at the point the
interactions were being built.

**Patch.** Both interactions are now computed inside the per-fold builder, immediately after
the behavioural join. That is also where they belong: half of each interaction is
fold-dependent, so the product is too.

**Why this cannot depend on outcomes.** The interactions are defined verbatim in the locked
protocol (§6) and are unchanged — only the point at which they are multiplied moved. The run
died during feature assembly, before any model was fitted, any threshold computed or any
economic number produced. Nothing about the result could have informed this repair.

**Rerun.** The sprint was re-executed from the top. No other change was made.
