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
4. **User Data file** — optional, identity review only. Scoring never needs it.
5. **as_of cutoff** — required for live shadow; it is "the time it is now" for the replay.
6. Press **Shadow-score** (live) or **Replay** (post-campaign).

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
