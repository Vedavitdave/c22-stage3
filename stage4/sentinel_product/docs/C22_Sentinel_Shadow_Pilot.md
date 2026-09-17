# C22 Sentinel — shadow pilot

**Two weeks. Nothing about account treatment changes.**

The purpose of the pilot is to answer one question with C22's own data: *does the warning
arrive early enough, often enough, and cleanly enough to be worth acting on?* Everything else
— interventions, automation, business cases — is downstream of that answer and is not part of
this pilot.

---

## Why a pilot is necessary

Sentinel was validated against a **realised-equity proxy**: account-campaign realised equity
falling below $4,800 after a trade opens. That is the only outcome reconstructible from trade
data. C22's automatic max-drawdown enforcement is the real event, and C22 has the record of it.

The pilot's central act is therefore simple: **replace the proxy with the real label** and
recompute the same numbers.

---

## What C22 supplies

1. Campaign User Trades files, as already produced.
2. The M1 XAUUSD market file covering those campaigns — **containing only fully closed
   candles at each scoring instant**. The frozen bar join takes the newest bar stamped strictly
   before the trade, which can be the candle containing it, so a file carrying a partially
   formed current minute would let the final OHLC of that candle reach `mkt_vol_30m` and
   `mkt_bar_age_min`. See the known live-time timing limitation in
   `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md`; closing it requires either this input discipline
   or a completed-candle cutoff in the integration, followed by appropriate revalidation.
3. **The official automatic breach record and timestamp** per account-campaign. This is the
   one input Sentinel has never had.
4. Optionally, the current campaign's User Data — and, for the returning-vs-first-appearance
   split, **earlier campaigns' User Data too**. C22 reassigns account IDs every campaign, so
   participants can only be recognised across campaigns by email. Without the history the
   cohort is reported unavailable rather than guessed, and the cohort KPI below cannot be
   measured.

## What C22 does

Runs `score_campaign.py` on a schedule during live campaigns, with `--as-of` set to the
current time, writing outputs to a local directory outside the repository. Reviews the queue
in the dashboard. **Changes nothing about any account.**

## What C22 gets back

Per campaign: the shadow queue, the account journeys, the failure-pathway counts and the
cohort labels — everything knowable while the campaign is running.

Outcome-based results are **withheld during the campaign by design**: warning coverage, lead
times, late-alert rates, breach rates per pathway and cohort outcome rates all report
`NOT AVAILABLE UNTIL CAMPAIGN CLOSE`. They arrive in a second, post-campaign run once the
campaign has closed and C22's official breach record is attached. A desk that sees a blank
there is seeing "not yet known", never "no breach".

---

## Pilot KPIs

| KPI | why it matters | validation reference |
|---|---|---|
| official breach recall before the event | does the warning arrive at all? | proxy: Red 62.4%, Critical 40.4% |
| median lead time | is there time to do anything? | Red ≈23 min, Critical ≈6 min |
| late-alert rate | the honest failure mode | ≈30–38% of Red/Critical alerts |
| false alerts per breach caught | what a warning costs | **no validation figure** — must be measured on deduplicated alerts, not trade rows |
| unique transition alerts per campaign | how much work the queue actually creates | **not preserved as a locked metric** — the pilot's first measurement |
| unique Red/Critical accounts per campaign | is the volume workable? | counted in **accounts**; no validation figure was preserved |
| scoring coverage / abstention rate | how much of the book can be ranked? | dev abstention 17.55% |
| band separation on the official label | does the ordering hold? | proxy: 2.6× Critical vs Green |
| returning vs first-appearance performance | does the validated cohort ordering hold? | 0.6170 vs 0.5628 |
| schema / processing failure rate | is the input pipeline stable? | a rename already caused one refusal |
| acknowledgement time | would a desk actually work the queue? | new |
| distribution drift | has the population moved from the frozen design? | Green 50 / Amber 25 / Red 15 / Critical 10 |

---

### Why alert volume is a measurement, not a claim

The one-look run preserved `band_table["Critical"]["alerts"] = 4,457`, a count of **Critical
trade rows**. It is not a count of deduplicated alert transitions, unique Critical accounts or
review cases, and dividing it by sixteen campaigns does not produce a desk workload. The queue
deduplicates to one current row per account — that is a tested property of the software — but
no locked aggregate metric records how many unique transition alerts a campaign produced.
**The pilot measures it. Nothing before the pilot can.**

## Success criteria — declared now, before the data

These are stated in advance so the pilot cannot be read backwards into a success.

**The pilot succeeds if, on C22's official breach label:**

1. Band ordering is monotone Green < Amber < Red < Critical, and
2. Recall before the event for Red-or-above is materially above the base rate, and
3. The number of unique Red/Critical accounts per campaign is small enough for a desk to
   review, and
4. The median lead time is long enough that *some* response is physically possible.

**The pilot fails, and Sentinel should not proceed, if:** band ordering does not hold on the
official label; or the late-alert rate is so high that warnings are mostly retrospective; or
alert volume is unworkable; or the schema pipeline cannot be kept stable.

A failed pilot is a real outcome and should be reported as one. It would not invalidate the
Campaigns 67–82 result; it would mean the proxy and the official event differ more than
expected, which is itself worth knowing.

---

## Rollout — in this order, and not out of it

1. **Shadow-score during campaigns, changing nothing about account treatment.**
2. **Compare Sentinel's warnings with C22's official automatic breach records afterwards.**
3. **Measure operational usefulness** — coverage, lead time, late and false alerts.
4. **Only then test a single intervention, under separate governance.**

No intervention is proposed before step 4, and step 4 is contingent on steps 1–3 showing
operational usefulness.

---

## Possible future interventions — pilot options only

**None of these is proven effective, currently used by C22, or shown to be causally useful.**
They are listed so that step 4 has something concrete to evaluate.

| option | what it would be |
|---|---|
| Automated warning | a message to the participant when the account first enters Red or Critical |
| Cooling-off prompt | an optional pause suggestion after a qualifying transition |
| Position-size safeguard | a soft cap or confirmation step while an account sits in Critical |
| Trader education | targeted material keyed to the failure pathway the account is following |
| Customer-retention intervention | outreach to participants whose journey suggests they will not complete |
| Internal risk monitoring | desk visibility only, with no customer-facing action at all |

Testing any of them means a control group and a pre-registered outcome, because the effect of
an intervention cannot be read off an observational comparison of warned and unwarned accounts.

**Explicitly out of scope and not implemented:** automatic account termination, automatic
B-booking, trading against the customer, leverage changes, and sanctions.

---

## The business case is a framework, not a number

**No financial ROI is claimed.** Sentinel has not been shown to change any outcome, because it
has not yet been allowed to act on one. What follows is the structure C22 can populate with
its own figures; the structure is ours, the numbers must be C22's.

```
value per campaign  =  (breaches warned in time)
                     × (share where an intervention would have changed the outcome)   ← unknown
                     × (C22's net exposure per breached account)                      ← C22's
                     − (alerts reviewed) × (C22's cost per review)                    ← C22's
                     + (retained participants) × (C22's retention value)              ← C22's
```

Only the first term is measurable from the pilot. The second is unknown until a controlled
intervention test runs, and it is the term that decides the sign of the whole expression. Any
figure quoted before that test would be invented.

---

## Governance and safeguards during the pilot

* Sentinel runs **alongside** automatic enforcement and never replaces it; C22's system remains
  the official source of truth for whether a breach occurred.
* No account is terminated, no leverage changed, no routing altered.
* Everything runs locally. No campaign data leaves C22's machine, and there is no network call
  in the application.
* Real account-keyed outputs are written outside the repository and are never committed.
* The identity review stays labelled **pending C22 policy interpretation** and cannot affect a
  score, a band, or a validation metric.
* The model, the bands, the abstention rule and the target definition are **frozen**. If drift
  appears, that is a finding to report — not a threshold to move.
