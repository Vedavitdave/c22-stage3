# Limitations and responsible use

Read this before acting on any score.

---

## The seven limitations that matter most

1. **The score is a RANKING, not a calibrated probability.** `class_weight=balanced` inflates
   predicted values. A score of 0.71 does not mean a 71% chance of anything; it means this
   account ranks above one at 0.62. The bands are quantile-defined precisely because the
   values are not probabilities.

2. **The target is a realised-equity PROXY**, not C22's official platform breach event:
   account-campaign realised equity falling below $4,800 after a trade opens.

3. **There is no intraday floating-equity label.** A float-through-and-recover is invisible to
   the proxy, and breached accounts stop trading, so the panel truncates exactly at the moment
   of interest. Both effects push in directions we cannot fully characterise.

4. **Approximately 30–38% of Red/Critical alerts arrived too late to act on** in validation.
   This is a property of the product, not a bug to be tuned away.

5. **Critical warning time is short** — a median of about 6 minutes (Red: about 23 minutes).
   Any intervention design has to fit inside that.

6. **Decision support, not automatic enforcement.** Sentinel does not determine whether a
   breach occurred and does not replace C22's automatic system.

7. **A known live-time market-bar timing limitation.** The frozen `market.attach` joins the
   newest bar whose timestamp is **strictly earlier** than the trade (`t_bar < t_trade`). It
   does **not** enforce `t_bar + 1min <= t_trade`. A bar stamped 10:31 covers
   10:31:00–10:31:59 and closes at 10:32:00, so a trade opening at 10:31:20 is joined to the
   10:31 bar — the candle containing it. The frozen evaluation and this product may therefore
   attach the **final OHLC values of the candle containing the trade** when the trade occurs
   after that candle's timestamp but before the minute closes. The affected frozen features
   are **`mkt_vol_30m`** (coefficient +0.0034) and **`mkt_bar_age_min`** (−0.0026). Those
   coefficients are small next to the dominant +0.5030 on `drawdown_used_frac`, but **the
   effect on the validated PR-AUC has not been quantified** — no sensitivity analysis exists,
   and none can be produced without reopening the spent holdout. Before operational shadow
   use, C22 should either provide only fully closed candles at each scoring instant, or the
   integration should enforce a completed-candle cutoff, followed by appropriate revalidation.
   This does **not** mean the saved one-look result is invalid, and it is **not** a claim that
   the effect is immaterial: it is an unquantified, disclosed timing limitation. The frozen
   module docstring in `stage4/code/market.py` describes the stricter rule and is inaccurate
   about the code's behaviour; it is left unmodified because the module is frozen.

---

## What the validation does and does not establish

**It establishes**, on one authorised evaluation of Campaigns 67–82 under a pre-registered
protocol: PR-AUC 0.6039 against a corrected hand-score baseline of 0.5250, a difference of
+0.0790 with a person-clustered 95% CI of [+0.0591, +0.0984] that excludes zero; monotone band
separation with Critical at 69.3% proxy rate against Green at 26.5%; and a cohort ordering that
replicated the development expectation.

**It does not establish** that acting on a Sentinel warning changes any outcome. No
intervention has been tested. The comparison between warned and unwarned accounts is
observational, and the accounts that got warned are exactly the accounts that were behaving
differently. Causal claims require a controlled test that has not been run.

**It does not extend** beyond XAUUSD single-day campaigns of the structure seen in Campaigns
33–82. Another instrument, another campaign format, or a materially different population
requires new validation.

---

## Things this product must never be said to be

Do not describe Sentinel, in a deck or anywhere else, as:

* a *validated fade strategy* — fade was investigated and **rejected**, twice;
* *proven profitable* — no financial outcome has been demonstrated;
* never *confirmed on unseen data* beyond the single authorised one-look evaluation
  that was actually run;
* supported by *"campaigns 67–82 support this model"* as an open-ended claim — that evaluation
  happened exactly once, under a spent seal, and its numbers are fixed;
* never *production deployed* — it is not, and saying so would be false.

The accurate phrase is: **Validated prototype ready for C22 shadow-mode evaluation.**

---

## Actions that are deliberately not implemented

Automatic account termination · automatic B-booking · trading against the customer · leverage
changes · sanctions.

None of these exist in the code, and none should be added on the strength of a ranking model
whose intervention value has never been tested.

---

## The identity review is not a compliance finding

When User Data is supplied, Sentinel may raise an **Identity review flag — pending C22 policy
interpretation**.

* It is **not** a confirmed compliance breach.
* It makes **no** claim that accounts were held at once or simultaneously.
* It is entirely separate from the model and **cannot** change any score, band or validation
  metric; a test asserts this.
* It never exposes a raw email address; a salted person ID is used.

How such a flag should be interpreted is C22's policy question, not a modelling output.

---

## Fairness and participant impact

Sentinel ranks accounts by behavioural and market features only. It never sees identity,
location, device, or any demographic attribute — those fields are banned at the feature
boundary on presence.

Two effects still deserve attention:

* **First-appearance accounts are ranked less well** than returning ones (0.5628 vs 0.6170
  PR-AUC). Any intervention keyed to Sentinel will therefore be less accurate for newcomers.
* **Accounts with no resolved history are not ranked at all.** They ABSTAIN, which means
  unknown, not safe. About 17.55% of development rows abstained. Treating an abstention as a
  clean bill of health is the most likely misuse of this product.

Any participant-facing intervention should be reviewed for whether it helps the participant or
merely protects the book. The pilot options list includes trader education and retention
outreach for that reason.

---

## Live mode tells you less, on purpose

A running campaign has no outcomes yet, so Sentinel withholds every outcome-dependent result
in live mode rather than estimating one from the trades that happen to have closed so far. If
you need warning coverage, lead times, late-alert rates or cohort outcome rates, the campaign
has to be closed and the run has to be a post-campaign one.

The failure this prevents is subtle and would have been easy to miss: before release 1.1.1,
setting `as_of` dropped trades opened after the cutoff but left the eventual profits of
already-open trades on the table, so a "live" review could report a breach that had not
happened yet. Treating a live blank as "no breach" reintroduces exactly that error by hand.

## The returning cohort is unavailable more often than you would like

C22 reassigns account IDs every campaign, so recognising a returning participant requires
earlier campaigns' User Data and an email match. When that history is not supplied, the split
is reported as unavailable. That is the honest answer: a single campaign's file contains no
evidence about prior appearances, and inferring one from account IDs would silently merge and
split people's histories.

It matters because the validated performance differs by cohort — 0.6170 PR-AUC for returning
participants against 0.5628 for first appearances. An unavailable cohort label means you
cannot tell which of those regimes a given account sits in.

## Drift is a finding, not a dial

The Model Health tab compares the observed band mix with the frozen development design. If it
has drifted, that is information about the population. **The bands do not move.** Retuning a
threshold to restore a familiar-looking mix would silently invalidate the only validation this
model has.

The same applies to the abstention rule, the feature set, and the target definition. Four
hashes are checked before every run so that changing any of them is loud rather than quiet.

---

## Data handling

Runs entirely locally; there is no network call in the application and a test asserts it.
Scoring never requires User Data. Real account-keyed outputs must be written outside the
repository and are never committed — every committed sample and screenshot uses synthetic
identifiers and RFC 2606 domains. Operational account IDs may be displayed locally so C22 can
act on them.

---

## If you remember one thing

An ABSTAIN is not a Green, a ranking is not a probability, and a proxy is not the event. All
three mistakes are easy to make and each one turns a useful warning system into a misleading
one.
