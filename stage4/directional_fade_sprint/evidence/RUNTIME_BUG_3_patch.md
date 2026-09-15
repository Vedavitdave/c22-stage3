# Performance repair 3 — the nested inner walk-forward did not finish

**Original failure.** The run exceeded the execution shell's limit with no output. The
protocol's inner threshold recomputed a full inner walk-forward *inside every outer fold*:
~24 outer folds x ~20 inner folds x 2 models, several hundred model fits over up to 40,000
rows each.

**Patch.** One expanding inner pass per model. For each campaign `k` it predicts `k` from
campaigns strictly less than `k`. For outer campaign `c`, the threshold is the 90th
percentile of the rows of that pass with `campaign < c`.

**Why this is identical, not an approximation.** The protocol asks for "inner walk-forward
predictions within the outer training campaigns". Every row of the single pass was already
fitted on campaigns strictly earlier than its own, so the subset with `campaign < c` *is*
that set, row for row. The nested version recomputed the same fits repeatedly. O(n) instead
of O(n^2), same numbers.

**Why this cannot depend on outcomes.** No result existed — the previous run produced no
predictions at all. Nothing changed about which data a fit may see, the percentile, the
`> 0` requirement, or the frozen family. The superseded nested implementation is retained in
the source as `_legacy_inner_threshold` rather than deleted, so the equivalence is
inspectable.

**Rerun.** The sprint was re-executed from the top. No other change was made.
