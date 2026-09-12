# What we found, in plain English

*For the C22 desk. No statistics vocabulary required. Every number here is measured on
campaigns 33–66. The fresh data — campaigns 67–82 — has not been opened.*

---

## The short version

We spent one bounded research sprint asking whether we could build something better than the
fade rule we already locked. **We could not.** We tried three ideas, and the honest answer on
all three is no.

We did build something better on the **risk-desk side**: a model that spots accounts heading
for a drawdown breach noticeably better than the hand-built scorecard we wrote earlier.

So the recommendation is: **keep the fade rule exactly as it is, and upgrade the risk
monitor.**

---

## What we tried, and what happened

**Idea 1 — train a model to predict which accounts are about to blow their drawdown limit.**

This worked. The trained model beats the hand-built scorecard in all 29 test campaigns — though in one of them the margin is too small to mean anything, and
it does it on both of the things we said in advance would count: it picks out the risky
accounts better, *and* its confidence levels are closer to reality.

But we want to be straight about **why** it wins. Almost all of the improvement comes from one
thing: it treats *how much of the 4% allowance an account has already spent* as a sliding
scale, where the scorecard used two coarse steps. A trader $150 into a $200 allowance is in
far more danger than one $30 in, and the scorecard treated them the same. That is a real,
useful fix. It is not a discovery of some hidden behavioural signature, and we are not going
to dress it up as one.

**Idea 2 — group traders into a few recognisable types.**

The grouping itself came out clean and stable. Four types, and they make intuitive sense:
steady-small, escalating-after-loss, fast-with-stops, and large-unstopped.

When we looked at how the locked fade rule performed inside each group, the table was
eye-catching: two groups where fading made about **+$22 per lot**, two where it **lost about
$11 per lot**. It looks like an obvious trade — fade these people, not those people.

**It does not work.** When we used those groups to decide *in advance* which trades to fade —
which is the only way you could actually use them — it was the **worst** of everything we
tried. The pattern was real in hindsight and worthless as a forecast.

This is the single most useful thing the sprint produced, because it is exactly the mistake
that is easiest to make and hardest to catch. If we had found that table by browsing the data
instead of by testing it properly, it would have gone into the report as a finding.

**Idea 3 — combine the risk model with the fade rule, and fade the highest-priority tickets.**

Adding the risk model to the fade decision changed the result by **26 cents per lot**. In
other words, nothing.

That is worth knowing rather than disappointing. The two tools answer different questions.
The risk model tells you *which accounts a human should look at today*. The fade rule tells
you *whether to take the other side of a particular ticket*. An account being likely to blow
up does not make its next ticket a good one to fade.

---

## Why we are not switching the fade rule

The best new fade candidate looked better on the headline number: **$9.49 per lot against
$2.86** for the locked rule, over the same campaigns.

We wrote down twelve tests, before we saw any of these numbers, that a challenger would have
to pass. It failed four:

- **Take away its three best campaigns and it loses money.** A rule that only works if you
  keep the best months is not a rule.
- **Two campaigns out of twenty-four produce 85% of the whole result.**
- **It was profitable in 15 campaigns out of 24.** We required 16, in line with the Stage 3
  standard.
- **This test cannot see an effect that small.** The smallest edge this data can reliably
  detect is about **$19 per lot**. The candidate claims about **$9**. Even if the $9 were
  real, this window could not prove it — so a $9 result here is as consistent with luck as
  with skill.

We also have to be honest about the incumbent: over these same campaigns, **the locked rule
itself is only +$2.86 per lot and profitable in half of them**. That is not a verdict on it —
its verdict comes from the fresh data, tested once — but it does say this stretch of history
is noisy, and that a $6 gap between two rules in it is not evidence of anything.

Swapping rules now would also cost us the thing that makes the final test worth running: we
committed to the current rule before seeing the data. Changing it after a search would turn
one clean test into a fishing expedition.

---

## One thing C22 should check on their side

In the User Data files, an account number does **not** appear to belong to the same person
from one campaign to the next. Across the development campaigns, **488 of 501 account numbers
show a different email address in every campaign they appear in**.

Our reading is that accounts are challenge slots that get re-issued to a new participant each
campaign. If that is right, it is useful and harmless for us — our locked rule only ever looks
within a single campaign, so it is unaffected — but it means **any analysis that follows "a
trader" across campaigns is really following a chair, not a person**. We have kept our own
work inside single campaigns because of it.

It could also be an artefact of how the files were put together. We cannot tell from the data
alone, so it would be worth one email to confirm.

---

## What we would like, if there is more to be had

Not more analysis of this data — we have used the budget we set ourselves, and the answers are
not hiding. The binding constraint is **how many distinct traders** there are, not how many
trades. More campaigns, or more participants per campaign, would let a real $9-per-lot edge be
told apart from noise. As it stands, it cannot be.

---

*Campaigns 67–82 have not been opened. The locked protocol is unchanged.*
