# C22 Sentinel — 3 to 5 minute live demo

Everything on screen is **synthetic**: `SYNTH-` account ids, RFC 2606 documentation domains,
an invented campaign 99. No real trader record is used at any point. Say that out loud once,
early, and move on.

**Before you start:** `cd stage4/sentinel_product && ./run_dashboard.sh`, sidebar filled in as
per `START_HERE.md`, **as_of left empty**. Have a second browser tab ready, or just change the
mode when you get there.

---

## 0 · The problem — 30 seconds

> "C22 already knows when an account breaches. Enforcement is automatic and it's instant.
> What C22 doesn't have is a ranked view of *which accounts are heading there* while the
> campaign is still running — and the data needed to work that out is already in the trade
> feed.
>
> That's the gap Sentinel fills. It doesn't replace enforcement. It ranks and explains."

---

## 1 · The queue — 45 seconds

**Tab 1, Live Shadow Queue.**

> "One row per account, Critical first. Six accounts here, two of them Critical.
>
> The important design decision is in the deduplication: an account that sits in Critical for
> forty trades produces **one** alert, not forty. In this demo, seven high-risk trade rows
> collapse to four alerts across two accounts. A queue that fires on every row is a queue
> nobody works."

Point at the **ranking score** column header.

> "Note the column name — *ranking score, not a probability*. 0.98 doesn't mean a 98% chance
> of anything. It means this account ranks above the one at 0.54. The bands are quantiles."

Point at the ABSTAIN row.

> "And that one abstains — no resolved history yet. Abstain means **unknown**, not safe. In
> validation, abstained rows hit the breach proxy at 42%, against a 43% base rate. Missing
> information, not a clean record."

---

## 2 · The explanation — 45 seconds

Stay on tab 1, widen the **top model drivers** and **context flags** columns.

> "Two different things, deliberately kept apart.
>
> The **drivers** are the arithmetic — standardised feature value times frozen coefficient.
> They sum with the intercept to the model's logit, and there's a guard that checks that
> reconciliation on every run. *This* is what produced the number.
>
> The **context flags** describe the trader: came off a loss, sized up 2.5× their own average,
> 282% of the drawdown allowance used, rarely sets a stop.
>
> A flag can be true while contributing almost nothing to this particular score. If you merge
> the two, a desk ends up defending a number with a reason that didn't produce it."

---

## 3 · The journey — 60 seconds

**Tab 2, Account Risk Journey.** Pick `SYNTH-CRIT-01`.

> "One account, every trade, scored as it would have been scored at the moment that trade
> opened — prior closed trades only, plus the market bar history.
>
> The dotted lines are the frozen band thresholds. The open circles are alerts: the upward
> crossings. The dashed red line is the breach proxy.
>
> **The gap between the first circle and that line is the entire product.** That's the warning
> time. Here it's a few trades. In validation the median was three trades — about 23 minutes —
> for Red, and two trades, about six minutes, for Critical."

Scroll to the drawdown and size charts.

> "Underneath: allowance consumed, and position size per trade. You can see the escalation."

---

## 4 · Did the warnings warn? — 45 seconds

**Tab 3, Campaign Evaluation.**

> "This is the tab that keeps us honest. Once the campaign closes, we replay it and ask
> whether the warnings actually warned — counted in **accounts**, never in alert rows.
>
> Warning coverage, late alerts, false alerts per proxy caught, median lead time. The bar
> chart puts every account into exactly one bucket: warned in time, alerted too late, alerted
> and nothing happened, hit the proxy with no alert, or quiet throughout."

Now switch the sidebar **mode to Live shadow**, set as_of to `2026-04-06 12:00:00`, re-run.

> "And in live mode — this same tab goes blank, on purpose.
>
> The campaign hasn't finished, so the outcomes don't exist. Setting a cutoff doesn't just
> hide later trades; it blanks the profit, close price and close time of every trade that
> hadn't closed yet, so nothing on screen *can* have been computed from something that hadn't
> happened. Withheld, never zero."

---

## 5 · The honest limits — 45 seconds

**Tab 6, Model Health & Evidence.**

> "Hashes first: four of them, checked before every scoring run. If the model on disk isn't
> the model that passed validation, nothing scores at all.
>
> Then the fixed validation numbers, from one authorised evaluation of sixteen campaigns.
> PR-AUC 0.6039 against a corrected hand-built baseline at 0.5250 — difference plus 0.079,
> confidence interval excluding zero. PR-AUC is a ranking measure; an uninformative ranking
> would score about 0.43 here, which is the base rate.
>
> Band separation: 26.5% of Green accounts hit the proxy, 69.3% of Critical. About 2.6×,
> monotone across all four bands.
>
> And the limits, on the same screen as the results — because roughly **30 to 38% of
> Red/Critical alerts arrived too late to act on**, and the median Critical warning was six
> minutes. That's a real constraint on what any intervention could look like."

Scroll to the fade block.

> "We also tested a directional fade strategy. It failed: minus $5.84 per lot, interval
> spanning zero. A second sprint pre-registered two more candidates and rejected both. That's
> reported as a negative result, not buried — and it's a failure to validate at this design's
> power, not proof that no edge exists."

---

## 6 · What we'd do next — 30 seconds

**Tab 7, Pilot & Intervention Framework.**

> "The ask is a two-week shadow pilot. Sentinel scores live campaigns and changes nothing.
> Afterwards we compare its warnings against C22's **official** breach records — that's the
> one input we've never had, because we validated against a realised-equity proxy.
>
> Only if that comparison holds up would anyone discuss an intervention, under separate
> governance. No financial return is claimed, because nothing has been intervened on yet."

---

## If someone asks a hard question

**"Is 0.6039 good?"** — It's a ranking measure, and the honest comparison is against the base
rate of 0.43 and against the best hand-built alternative at 0.525. It's a real but moderate
improvement, and the confidence interval on that improvement excludes zero.

**"Why not just use the drawdown percentage?"** — That's essentially the hand-score baseline,
and Sentinel beats it. Drawdown consumed *is* the single largest driver in the model; the
other seventeen features are what add the separation.

**"What if it's wrong?"** — In shadow mode, nothing happens. That's why the pilot is shadow
first.

**"Can it stop breaches?"** — Unknown, and we don't claim it. It can rank and explain. Whether
acting on a warning changes an outcome needs a controlled test nobody has run.
