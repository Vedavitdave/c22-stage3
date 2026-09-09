# Pre-registration: how the risk prototype will be evaluated on Campaigns 67–82

**Written and hashed BEFORE Campaigns 67–82 are opened.** Fixed now so that the risk side of
the final run is judged against criteria chosen in ignorance of its answer, exactly as the
fade side is.

**Date:** 9 September 2026. **Campaigns 67–82 outcome seal: INTACT.**

---

## 1. What this plan governs, and what it explicitly does not

Stage 5 has been removed. Stage 4 is the final competition submission, so the risk prototype
is not a thing to integrate later — it ships as half of the deliverable, inside the unified
**C22 Behavioural Risk and Fade Decision Engine**. That makes it worth pre-registering its
evaluation rather than describing it afterwards.

**This plan does NOT:**

- create a second confirmatory profit test;
- allow the risk tier to change the primary statistical fade verdict;
- allow any parameter, weight, cut or tier boundary to move on the basis of what the holdout
  shows. The weights were declared, not fitted, and they stay declared.

The unified engine is an **operational integration**. It is not a claim that combining the
two makes more money, and no number produced under this plan may be presented as one.

## 2. What will be reported, and nothing else

For campaigns 67–82, scored once, with every constant frozen:

1. **Tier distribution** — the count and share of scored trades in each of ABSTAIN, NORMAL,
   ELEVATED, HIGH, CRITICAL.
2. **Abstention rate** — the share of trades where the engine declines to automate for want
   of resolved history, reported as its own number rather than folded into NORMAL.
3. **Confidence / history-sufficiency coverage** — the distribution over NONE, LOW, MEDIUM,
   HIGH, and the median supporting-history counts behind each tier.
4. **Approximate breach-proxy rate by tier** — the share of trades in each tier whose
   account-campaign later crosses the realised-equity proxy threshold. Reported with the
   proxy's limitations attached every time (§4).
5. **Ordering check** — whether the proxy breach rate is non-decreasing from NORMAL through
   ELEVATED, HIGH, CRITICAL.
6. **Action-matrix distribution** — how many trades land on each operational action, so C22
   can see the alert volume a desk would actually face.

## 3. The ordering check, defined now

Let `r(t)` be the proxy breach rate in tier *t*, over the four live tiers in order
NORMAL → ELEVATED → HIGH → CRITICAL. ABSTAIN is excluded from the ordering (it is not a risk
level, it is a refusal to state one) and is reported separately.

- **REPRODUCES** if `r` is non-decreasing across all four.
- **PARTIALLY REPRODUCES** if `r(CRITICAL) > r(NORMAL)` but the sequence is not monotone.
- **DOES NOT REPRODUCE** if `r(CRITICAL) <= r(NORMAL)`.

Development reference, for comparison only: NORMAL 31.4% → ELEVATED 39.1% → HIGH 51.3% →
CRITICAL 58.1%, monotone; ABSTAIN 43.7%, above NORMAL by design.

**If the ordering does not reproduce, that is reported plainly as a failure of the risk
prototype on fresh data.** No weight is retuned, no tier boundary is moved, no subgroup is
found in which it does work. The prototype would then be presented to C22 as an explainable
monitoring tool whose ranking did not generalise, which is a useful thing to know and a
legitimate thing to submit.

## 4. The breach label is a proxy, and stays labelled as one

Constructed from realised close-to-close equity only: an account-campaign is marked as
breaching when cumulative `netProfit` takes equity below $4,800 (the 4% maximum drawdown),
and a trade is labelled if it opened before that first breaching close. Three limitations
travel with every number computed from it:

1. only **realised** P&L is observable, so an intraday dip that recovered is invisible;
2. accounts that breach **stop trading**, truncating the panel at the moment of interest;
3. it is forward-looking by construction — correct for a monitoring label, wrong for a fade
   estimand, and it is never used in the fade validation.

**The output is a breach-risk TIER, never a calibrated probability**, and no number in this
evaluation may be written as one.

## 5. Integrity

Sections 2–4 may not change after the holdout is opened. If this plan turns out to be badly
specified, the honest move is to record that in the trials log beside the result it produced
— not to edit this file.
