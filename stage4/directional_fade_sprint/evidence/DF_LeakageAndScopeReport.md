# Leakage and scope test report — direction-aware fade sprint

**35 guards, all passing.** Run before execution and again after. No campaign 67–82 file is
opened, read, hashed or counted by the sprint or by any test in it.

## Scope

| guard | result |
|---|---|
| scope assertion refuses campaigns 67, 70, 82 | PASS |
| scope assertion accepts only 33–66, refuses 32 | PASS |
| no sprint source names the seal flag or the locked holdout runner (tokenised, strings and comments stripped) | PASS |
| loader refuses a directory containing a holdout file | PASS |
| runtime assertion on resolved source files, loaded rows, roster, Sentinel predictions and every cohort-habit training window | PASS |

Campaigns actually loaded: **33–66**, maximum campaign **66**, 46,520 rows, 502 accounts.
M1 restricted to `t <= 2026-07-03 16:59:10+00:00`, the last campaign-66 open.

## Time and leakage

| guard | result |
|---|---|
| only fully completed bars are used — anchor age ≥ 1.0 min for entries at +1s, +30s, +59s past a bar stamp | PASS |
| future-market mutation: every bar at and after entry tripled, features bit-identical | PASS |
| truncation: every bar from entry onward deleted, features bit-identical | PASS |
| side-aligned returns flip sign with the side; unsigned returns do not | PASS |
| side sign audited, not guessed — an unrecognised value refuses the run | PASS |
| inner threshold never sees the campaign it will score | PASS |
| preprocessing fitted on train only; refuses reordered columns | PASS |

**The conservative anchor.** The audited `market.attach` takes the newest bar with
`t_bar < t_trade`. A bar stamped `t_bar` covers `[t_bar, t_bar + 1min)`, so for a trade at
10:30:45 it returns the 10:30 bar — which had not finished. For a breach-risk model that is
minor; for a directional model it is fatal, because the in-progress minute contains the very
move the trade is about to be judged against. The directional features anchor on the last
bar satisfying `t_bar + 1min <= t_trade`. **Observed median anchor age 1.46 min, minimum
1.00 by construction.** The audited function is neither modified nor redefined.

**The cohort-habit leak, found in my own draft before anything ran.** Cohort habit constants
were being fitted once over all of 33–66. `sprint_features` already separates
fold-independent within-campaign statistics from the fold-dependent cohort fallback; the
fallback is now re-fitted inside **every outer and inner fold** on that fold's training
campaigns only. Fitting it once would let a late campaign's habits inform an early fold — a
leak even though it never touches an outcome.

## Identity and compliance

| guard | result |
|---|---|
| input allow-list rejects any extra or missing column | PASS |
| every banned current-trade field refused **on presence**: `profit`, `netProfit`, `reverseProfit`, `closePrice`, `closeDateTime`, `durationSec`, `slPrice`, `tpPrice` | PASS (8/8) |
| identity and compliance columns refused on presence: `accountId`, `person_id`, `account_key`, `email`, `ip_address`, `device_id`, `telegram_username`, `multiple_account_compliance_breach`, `compliance_status`, `linked_account_count` | PASS (10/10) |
| no identity value appears in the frozen family | PASS |

`person_id` is used **only** to cluster the bootstrap. Unmatched accounts receive a
`(campaign, accountId)` singleton cluster. Identity match rate 99.69%; 1,020 clusters in
F1's selection, 849 in F2's. No raw email is written to any output.

## Determinism and family closure

| guard | result |
|---|---|
| bootstrap deterministic at seed 42; a different seed gives a different interval | PASS |
| Holm applied across exactly two candidates | PASS |
| candidate family closed at exactly `{F1, F2}` | PASS |
| model configurations are the declared ones; B=2,000, seed 42, 90th percentile | PASS |

## Post-lock repairs

Three, each with the original failure preserved verbatim and each provably
outcome-independent — all three occurred before any model prediction existed:

1. `RUNTIME_BUG_1` — `n_prior_stops_campaign` attached at the wrong point.
2. `RUNTIME_BUG_2` — the two Sentinel interactions computed before the per-fold join.
3. `RUNTIME_BUG_3` — nested O(n²) inner walk-forward replaced by one expanding pass,
   mathematically identical; the superseded implementation is retained in source as
   `_legacy_inner_threshold` so the equivalence is inspectable.
