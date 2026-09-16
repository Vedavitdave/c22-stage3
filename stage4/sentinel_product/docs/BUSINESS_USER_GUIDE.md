# Business user guide

No code. This is how to work the queue and how to read what you see.

---

## What Sentinel is for

C22 already knows when an account breaches — enforcement is automatic and it stays the source
of truth. Sentinel tells you **which accounts are heading there, before they arrive, and why**.
Then, after the campaign, it tells you honestly whether those warnings actually warned.

Sentinel never terminates an account, never changes leverage, never changes routing, and never
decides that a breach occurred.

---

## Starting it

```
./run_dashboard.sh
```

In the sidebar:

1. **Mode** — *Live shadow* while a campaign is running, *Post-campaign evaluation* once it
   has closed.
2. **User Trades file** — the campaign's trade file.
3. **M1 XAUUSD market file** — the minute bars.
4. **User Data file** — optional, identity review and cohort labelling. Scoring never needs
   it. It must be the same campaign as the trade file.
5. **Historical User Data** — optional; a folder, or one file per **earlier** campaign. This
   is what makes the returning-vs-first-appearance split possible.
6. **as_of cutoff** — required for live shadow; it is "the time it is now" for the replay.
7. Press **Shadow-score** (live) or **Replay** (post-campaign).

Everything runs on your machine. No campaign data leaves it.

---

## The seven tabs

**1. Live Shadow Queue.** One row per account, Critical first. The six cards at the top are
your situation in one glance: accounts, coverage, currently Red, currently Critical, accounts
alerted, abstained. Filter by band, by newly-alerted-only, by coverage, or by text in the
drivers and context flags. Acknowledge an alert to take it off your working list for this
session. Export the queue as CSV.

**2. Account Risk Journey.** Pick one account and see its score over time against the band
thresholds, with a circle at each alert and a dashed line at the breach proxy. **The gap
between the first circle and that line is the warning time this product exists to create.**
Below it: drawdown allowance used, position size per trade, and the full trade table.

**3. Campaign Evaluation.** The honest scorecard, counted in accounts: how many accounts hit
the proxy, how many were warned **first**, warning coverage, late alerts, false alerts per
proxy caught, and median lead time. The bar chart shows every account by what actually
happened.

**4. Failure Pathways.** What high-risk accounts were *doing* when risk turned — drawdown
consumed, loss streaks, sizing escalation, weak stop habits, already in drawdown — singly and
in pairs. Descriptive, not causal. This is the tab campaign and rule design should read.

**5. Cohort Comparison.** Predeclared cohorts only: returning vs first appearance (needs User
Data), plus band and coverage cohorts. Nothing is invented from the data in front of you.

**6. Model Health & Evidence.** Hash verification and guard outcomes for this run, coverage,
band-mix drift against the development design, feature missingness — then the fixed Campaigns
67–82 validation numbers, the limitations, and the fade research negative result.

**7. Pilot & Intervention Framework.** The rollout, the intervention options a pilot could
evaluate later, and the pilot KPIs.

---

## Reading a row

| what you see | what it means |
|---|---|
| **band** | Critical / Red / Amber / Green / ABSTAIN |
| **ranking score** | a rank, **not** a percentage chance of breach |
| **change vs previous trade** | how fast risk is moving — often more useful than the level |
| **new alert** | this account has just crossed *up* into Red or Critical |
| **top model drivers** | the arithmetic that produced this score |
| **context flags** | what the trader is doing, in plain words |
| **history (closed trades)** | 0 means ABSTAIN — no resolved history yet |
| **review note** | the band's standing review priority |

**Model drivers and context flags are different things.** A flag such as "sized up 1.8x vs own
average" can be true while contributing very little to *this row's* score. Sentinel keeps them
apart deliberately, so a desk never defends a number with a reason that did not produce it.

---

## In live shadow mode, outcomes are withheld — not zero

A campaign that is still running has not produced its outcomes yet, so Sentinel does not show
them. **Campaign Evaluation is blank in live mode**, and so are breach-proxy results, realised
equity, warning lead times, breach rates per pathway, and cohort outcome rates.

This is deliberate, and it is stronger than hiding a column. When you set an `as_of` cutoff,
Sentinel blanks the profit, close price, close time and duration of every trade that had not
closed by that moment, so nothing on screen — or in any export — can have been computed from
something that had not happened yet. A blank here means **not yet known**. It never means
"no breach".

What you still get, because all of it is knowable at the cutoff: the queue, every score and
band, the drivers and context flags, alert transitions, the account journey, peak band, when
risk first turned, how many trades have passed since that alert, failure-pathway counts, and
cohort labels and counts.

To see whether the warnings actually warned, re-run the same campaign in **post-campaign
evaluation** mode, with no cutoff, once it has closed.

## If the campaign has not actually finished

Post-campaign mode assumes the campaign has closed. If the file still contains trades that
have not closed, Sentinel says **INCOMPLETE OUTCOMES** in red at the top and withholds the
same things live mode does. It does not quietly report a complete evaluation over a campaign
that is still running — which would look entirely normal and be entirely wrong. Score it in
live shadow mode while it runs, and replay it here once every trade has closed.

## Returning vs first appearance needs COMPLETE earlier campaigns

C22 reassigns account IDs every campaign, so an account ID tells you nothing about whether the
person behind it has been here before. The only reliable link is the participant's email
address, and that means Sentinel has to see **earlier campaigns' User Data** to recognise
anyone.

There is a second, sharper requirement. "First appearance" means the participant appears
**nowhere** in C22's observable history, which begins at campaign 33. So the validated split
needs every campaign from 33 up to the one before this one. If campaign 40 is missing and the
participant traded in campaign 40, calling them a first appearance is simply wrong.

Point the *Historical User Data* box at a folder of earlier campaigns' files:

* **all of them** → you get *returning participant* and *first appearance*, and the validated
  cohort evidence beside them;
* **some of them** → you get *observed previously in supplied history* and *history incomplete
  — prior appearance unknown*, the tab names exactly which campaigns are missing, and the
  validated evidence is deliberately not shown, because there is no validated cohort for it to
  describe;
* **none** → the cohort is reported unavailable.

Sentinel will not guess from the current file, because the current file cannot contain the
answer.

Email addresses are read on your machine, normalised, and used only to check membership.
Nothing that identifies a person appears in any table or export.

## Four things that will otherwise catch you out

1. **The score is a ranking, not a probability.** 0.71 is not a 71% chance of anything. It
   means this account ranks above one at 0.62.
2. **ABSTAIN is not Green.** It means *unknown*. A brand-new account is the one you know least
   about, and about 17.5% of development rows abstained.
3. **The outcome is a proxy.** Realised equity below $4,800 after a trade opens — not C22's
   official breach event. A float-through-and-recover is invisible to it.
4. **Some alerts arrive too late.** In validation, roughly 30–38% of Red/Critical alerts came
   after the proxy event, and the median Critical warning was about six minutes. Plan for
   that; do not be surprised by it.

---

## An alert is one alert

Sentinel alerts only on the **upward crossing** into Red or Critical. An account that sits in
Critical for forty trades produces **one** alert, not forty. Everything on the evaluation tab
is counted in accounts for the same reason.

---

## What a drifted band mix means

The Model Health tab compares the observed band mix with the development design (Green 50%,
Amber 25%, Red 15%, Critical 10%). A drifted mix is **a finding about the population, not a
reason to move a threshold**. The bands are frozen. If the mix has moved a long way, that is
information for C22 about the campaign — raise it, don't tune it away.

---

## What to do with a Critical account today

During the shadow pilot: **nothing to the account.** Look at the journey, note what the drivers
and flags say, and record whether the warning would have been actionable. That record is the
pilot's output. Interventions come later, under separate governance, and only if the shadow
evidence supports them.

---

## If Sentinel refuses

A refusal is a red box with the exact reason and **no partial scores**. That is the design
working: a file whose schema, timestamps or campaign identity Sentinel does not understand
gets scored not at all rather than scored wrongly. Fix the input and run again;
`docs/INPUT_DATA_CONTRACT.md` lists every refusal condition.

---

## Identity review

If you supply User Data, Sentinel may raise an **Identity review flag — pending C22 policy
interpretation**. That is all it is. It is not a confirmed compliance breach, it makes no claim
that accounts were held at once, it is entirely separate from the model, and it cannot change
any score, band or validation metric.
