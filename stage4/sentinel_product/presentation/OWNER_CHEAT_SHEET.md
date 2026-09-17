# C22 Sentinel — one page, plain English

## What we built

A risk-ranking tool that reads a campaign's trades while it is running and tells a desk
**which accounts look most likely to breach, and why**. It runs on your own machine, changes
nothing about any account, and afterwards replays the campaign to check whether its warnings
actually warned.

C22's automatic max-drawdown enforcement stays exactly as it is. Sentinel is a layer of
information on top of it, not a replacement for it.

## Why it matters

Today the breach is detected when it happens. The information needed to see it coming is
already in the trade feed, and nobody is reading it that way. Sentinel turns that into a
ranked queue with an explanation attached to every row, plus a structured post-campaign
review of what the risky accounts were actually doing.

The plausible value is in **review prioritisation** (which accounts to look at first),
**warning timing** (how much notice there is), and **campaign intelligence** (which behaviour
patterns cluster around failure). We have not measured a financial benefit and do not claim
one.

## What the score means

A **ranking**, not a probability. Higher means "ranks above", nothing more. The four bands —
Green, Amber, Red, Critical — are fixed quantile cut-offs from development and never move.

**ABSTAIN is not Green.** It means the account has no resolved history yet, so the model
declines to rank it. In validation, abstained rows hit the breach proxy at 42.2% against a
43.1% base rate — an abstention is missing information, not safety.

The target is a **realised-equity proxy** — equity below $4,800 after a trade opens — which is
what can be reconstructed from trade data. It is not C22's official platform breach event.
Closing that gap is precisely what the pilot is for.

## What validated

One authorised evaluation on sixteen sealed campaigns, 26,751 scored trades:

| | |
|---|---|
| Sentinel PR-AUC | **0.6039** |
| Corrected hand-built baseline | 0.5250 |
| Difference | **+0.0790**, 95% CI [+0.0591, +0.0984] — excludes zero |
| Uninformative ranking would score | ≈0.431 (the base rate) |
| Breach-proxy rate, Green → Critical | 26.5% → 42.8% → 53.6% → **69.3%** (≈2.6×, monotone) |
| Warning before the proxy, Red-or-above | 62.4% of breaching accounts, median ≈23 minutes |
| Returning vs first-appearance PR-AUC | 0.6170 vs 0.5628 — the ordering predicted before the seal opened |

**PR-AUC is not accuracy.** It measures how well a ranking pushes the eventual cases towards
the top. Never say "60% accurate".

## What failed, and we say so

- The **locked fade gate** failed its one confirmatory test: −$5.84 per lot, CI [−15.46,
  +4.30], positive in 6 of 16 campaigns against 11 required. No fade decision is active.
- A follow-up **directional fade sprint** pre-registered two candidates and rejected both.
- **Personalisation** was tested four ways on development data and rejected every time.

All three are failures to validate at these designs' power — not proof that no edge exists.

## The honest limitation to lead with

Roughly **30–38% of Red/Critical alerts arrived too late to act on**, and the median Critical
warning was about **six minutes**. Any intervention has to fit inside that, or target the
earlier Red band instead.

## Likely questions

**"Can you prove it prevents breaches?"** No — and nobody can yet, because nothing has been
intervened on. That needs a controlled test, which is step four of the proposed rollout.

**"Is it production ready?"** No. It is a validated prototype for shadow evaluation. It runs
end to end, has 168 passing tests and a fresh-environment proof, but it has never scored a
live campaign.

**"Why is the score not a probability?"** The model uses balanced class weights, which inflate
the predicted values. Rather than dress that up with a calibration layer, we report a ranking
and define the bands by quantile. (The Platt scaling you may see in the evidence belongs to
the *hand-score baseline*, so the two could be compared on the same footing — not to Sentinel.)

**"What about the accounts flagged for multiple ids?"** Those are **review flags pending C22
policy interpretation**. They are not proven compliance breaches, they make no claim about
simultaneous use, and they cannot change any score.

**"What do you need from us?"** Two weeks of shadow scoring, and the one input we have never
had: C22's official breach record and timestamp per account-campaign.

## The ask

A shadow pilot. Sentinel scores live campaigns alongside enforcement and changes nothing.
Then we compare its warnings with the official breach record, measure whether the warnings are
early enough and few enough to be workable, and only then discuss whether any intervention is
worth testing.
