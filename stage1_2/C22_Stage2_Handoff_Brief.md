# C22 × NTU veNTUre — Project Handoff Brief

**Prepared for:** consulting/advisory context
**Student:** Vedavit Amit Dave (Solo 7 — one of 9 solo entrants vs 13 teams)
**Date:** 4 August 2026
**Current stage:** Stage 2 — Feature Engineering

> ⚠️ **DEADLINE: Stage 2 due 7 August 2026 — 3 days remain.** 10 of the 13-day window
> (25 Jul – 7 Aug) has elapsed. No feature code has been written yet. Scope must be
> managed accordingly; see "Immediate priorities" at the end.

---

## 1. The business

C22 Pte Ltd runs paid, prop-firm-style **1-day trading challenges** on gold (XAUUSD).
Participants get a simulated USD **$5,000** account and must hit **+8%** (→ $5,400)
without breaching **−4%** drawdown (→ $4,800), at 1:50 leverage. Most fail.

C22 **B-books** — it takes the opposite side of customer trades rather than passing them
to market. The strategic question for this project: *which traders/trades are worth
fading (betting against), and how does rule design shape participant behaviour?*

**Target variable: `reverseProfit`** — C22's estimated profit from taking the opposite
side of a given trade, net of C22's own execution costs. C22 has explicitly confirmed
this is the metric they care about, over net profit. It is fixed as the target for
Stages 1–3.

### The cost model (verified)

```
reverseProfit = −profit − (amount × cost_per_lot)
cost_per_lot  = MASTER_SPREAD + SLAVE_SPREAD + SLAVE_COMMS
              = −7 + 7 + 7 = 7 points/lot = $7/lot
```

C22 quotes traders a **−7 point spread** (trader enters at the bid), which aligns the
trader's fill price with C22's own reverse fill and cancels the entry-gap cost. What
survives is commission on C22's real-market reverse execution. **The $7 is commission,
not spread.** For XAUUSD: 1 lot = 100 oz, 1 point = 0.01 → 7 points/lot = $7/lot.

Note this is *C22's* cost of fading — distinct from the `commission` column, which is
what participants pay and which accrues to C22 as the house.

---

## 2. The data

Location: `Documents/C22/C22 x VeNTUre 2026/Datasets/`

| Asset | Detail |
|---|---|
| User Trades | 34 campaign files, campaigns 33–66, 24 Feb – 3 Jul 2026, XAUUSD only |
| Combined | `all_trades_combined.csv.gz` — **46,520 trades, 502 accounts**, 1 row = 1 completed trade |
| User Data | trader identity (account / email / IP) — **PII, PDPA-sensitive** |
| Glossary | column definitions (`lotSize`=100 oz/lot contract size; `amount`=number of lots) |
| Phase 1 Rules | PNG — the challenge rulebook (see §5) |
| Spread Explainer | PDF — cost model derivation |
| Kickoff Recap | PDF — mission, 6-stage plan, judging criteria |

**Data quality note:** campaigns 41 & 66 were originally exported with ID columns mangled
into scientific notation. C22 has re-issued both **as `.xlsx`** — but the old corrupt
`.csv` files still sit alongside them in the folder. **Any loader must prefer the `.xlsx`
for campaigns 41 and 66**, or it will silently ingest the corrupt copies. All ID columns
should be read as strings. The combined file predates the fix; corruption was ID-only so
existing analyses are unaffected, but it must be rebuilt before the Stage 2 feature table.

**Population caveat:** largely closed cohort — 499 of 502 accounts appear across the full
window, with re-entry into up to ~23–26 campaigns per trader.

---

## 3. Stage 1 findings (memo submitted 24 Jul)

**1. Participant losses are almost entirely fees, not bad predictions.**

| Component | Amount | Share |
|---|---|---|
| Directional (`profit`) | −$11,834 | 3.8% |
| Commission | −$299,240 | **96.2%** |
| Swap | $0 | 0% |
| **Net** | **−$311,074** | 100% |

Mean 92.7 trades per account. Participants lose by **overtrading**, not by being
directionally wrong.

**2. Fading everyone loses money.** Commissions already accrue to C22 as the house and
cannot be faded again, so fading can only monetise the −$11,834 directional slice — which
does not cover the cost of fading. **Fade-everyone = −$47,918.**

**3. The opportunity is real but conditional on selection.** Perfect-hindsight selection
of the 247/502 traders with positive lifetime fade-value would have earned **+$180,791**.
This is an unachievable upper bound (look-ahead), but with the floor it defines a **~$229k
range** any real selector operates within.

**4. Key negative result — historical fade-value does not persist.** Temporal split
(campaigns 33–49 vs 50–66, n=499): **Spearman −0.05, 95% CI [−0.13, 0.04]**. The most
direct selector is rejected. *Important framing: this rejects one predictor, not the
target. `reverseProfit` remains the target.*

**5. Behavioural metrics are no more persistent at trader level.** Pre-registered test of
no-stop-loss rate and trades-per-campaign: all CIs span zero. **But** diagnostics found
behaviour is highly **reproducible within a campaign** (reliability 0.71–0.72) while only
**~10% trait-like across campaigns** (ICC ≈ 0.09–0.10).

**→ This is the pivot that defines Stage 2:** static trader profiling rests on a weak
foundation; **contemporaneous, within-campaign behaviour at the trader-campaign unit** is
the leading (still untested) hypothesis.

Other descriptive findings: 52.9% of trades carry no stop-loss; cohort mean no-SL rate
declined over the window (≈0.66 → ≈0.43, r = −0.55 with campaign order).

---

## 4. Mentor feedback on the Stage 1 memo, and how it was resolved

**Praised:** the commission-vs-directional decomposition explaining why fading everyone
loses; honest reporting of the persistence null rather than modelling around it. Also
confirmed: **no lookahead issue** — the stop-loss feature is order-time and descriptive.

**Two required fixes, both now complete.**

### Fix 1 — sensitivity on the per-lot cost ✅

*Criticism:* every headline number depends on an unvalidated $7/lot constant.

*Resolution:* Since `FadeEveryone(c) = Σ(−profit) − c × Σ(amount)` is **linear in cost**,
the breakeven can be solved directly rather than grid-searched.

- Formula verified: reproduces C22's `reverseProfit` column exactly on **45,313 / 46,520
  rows** (remainder differ by cents — upstream rounding).
- Σ(−profit) = **+$11,833.93**; Σ(amount) = **8,549.44 lots**
- Breakeven cost = 11,833.93 / 8,549.44 = **$1.384/lot**

**Conclusion: fade-everyone only breaks even if C22's cost fell to $1.38/lot — an 80%
reduction below the confirmed $7.** The finding is robust with a ~5× margin. This
converts a Limitations hedge into a validated result.

### Fix 2 — winsorized persistence re-run ✅

*Criticism:* trader-level fade-value is driven by a few large trades, so the persistence
null may be outlier noise rather than a real finding.

*Resolution:* re-ran the temporal split with per-trade `reverseProfit` winsorized at three
levels, with bootstrap CIs.

| Version | ρ | 95% CI | p |
|---|---|---|---|
| Raw (memo baseline) | −0.049 | [−0.136, +0.040] | 0.27 |
| Winsorized 5/95 | −0.046 | [−0.133, +0.037] | 0.31 |
| Winsorized 1/99 | −0.053 | [−0.136, +0.037] | 0.24 |
| Winsorized 0.5/99.5 | −0.053 | [−0.137, +0.032] | 0.24 |
| Mean per-lot (winsor 1/99) | −0.001 | — | 0.97 |

Concentration diagnostic: the top 1% of trades account for only **6.6%** of total
|reverseProfit| (top 5% → 22.9%).

**Conclusion: the null is real, not an outlier artifact.** The distribution was never
outlier-dominated at trade level, so there was little for winsorizing to remove. The
result is stable across every specification.

*Refinement to carry into the write-up:* this does not contradict the memo's observation
that fade-value has near-zero reliability — but the cause is **irreducible noise across
many trades**, not distortion by a few giants. The memo's wording should be corrected.

---

## 5. The Phase 1 rulebook (basis for pass/breach labels)

C22 clarified that pass/breach labels are **not a supplied file** — they must be derived
in code from the rules. With a $5,000 start:

| Objective | Threshold |
|---|---|
| Profit target | equity ≥ **$5,400** (+8%) |
| Max daily drawdown | equity ≤ **$4,800** (−4%), equity-based, incl. floating |
| Max total drawdown | −4% |
| Min unique trade ideas | 5 |
| Leverage / symbol / duration | 1:50 / XAUUSD / 1 day |

**Consistency & gambling rules:**

| Rule | Definition | Severity |
|---|---|---|
| **A · ATLSR** | highest lot ≤ 2× lowest (valid band: avg×2 to avg÷4) | hard breach |
| **B · Anti-martingale** | any trade > **2.5× the average lot of prior trades** | hard breach |
| **C · Profit distribution** | no single trade idea > 30% of total realized profit | hard breach |
| Grid / averaging-down | 3+ same-direction entries within 30s at a worse price | soft (profits stripped) |
| Trade-idea grouping | entries within 3 min (same symbol + bias) = one idea | definitional |

Hard breach ⇒ instant termination. Also breaching: trading in a news window (±2 min around
high-impact events), EA/automation, hedging across pairs or accounts, multiple accounts,
more than one challenge cycle.

**Strategic significance:** Rule B is, almost verbatim, a **pre-trade sequential
position-sizing feature** — it looks only backward at prior lots and is computable the
instant an order opens. C22 has effectively published a list of behaviours it already
considers pathological. Features grounded in the rulebook come with built-in
business justification.

---

## 6. What Stage 2 requires

**Deliverable: a documented feature set (code + short brief).** Three components:

1. **Feature table** — one row per trade, engineered features as columns, across all
   campaigns. Every feature must be **pre-trade only** (computable at `openDateTime`;
   nothing using the trade's own result or anything after). Plus a **data dictionary**:
   name, meaning, behaviour captured, calculation.

2. **Feature checks** — for each feature, evidence of signal:
   - measured in **`reverseProfit` per lot, after the $7/lot cost** (not win rate, not
     total dollars — per-lot is size-neutral; note `reverseProfit/amount = −profit/amount − 7`
     is already net of cost)
   - tested **walk-forward by campaign** (thresholds set on earlier campaigns, tested on
     later) — **no random splits**
   - reported with a **confidence interval or significance test**

3. **Brief (1–2 pages)** — hypotheses addressed, what worked, **what failed (failures are
   required, not optional)**, and what carries into Stage 3.

**Scope:** 5–8 features across more than one behaviour type — loss response, position
sizing, stop-loss use, drawdown state, timing. Sequential where it matters ("what the
trader did right after a loss," not account averages). Use the real $5,000 balance and
derived pass/breach labels; stop using profit/loss sign as a stand-in.

**Assessment emphasis (from Kickoff):** technical quality, business value, practical
implementation, **innovation**. Repeated theme: *robustness beats a flattering backtest.*
Named target behaviours: revenge trading, size escalation, adding to losers, over-betting
a single idea.

---

## 7. Methodological commitments established

- **Target is fixed:** `reverseProfit`. Predictors change; the target does not.
- **Pre-trade discipline:** the decision point is `openDateTime`. Safe fields:
  `openDateTime`, `openPrice`, `amount`, `side`, `slPrice`, `tpPrice`, `accountId`,
  `campaign`. Forbidden (own-trade outcomes): `closeDateTime`, `closePrice`,
  `durationSec`, `profit`, `commission`, `netProfit`, `reverseProfit`. Outcomes of
  **prior, already-closed** trades are legitimate.
- **Ordering:** sequential features must sort by **`openDateTime`**, not `closeDateTime`.
  Close-time ordering both (a) excludes still-open positions the trader genuinely knew
  about, and (b) admits trades not yet placed — a silent lookahead leak.
- **Validation:** walk-forward by campaign only. No random splits. Always report CIs.
- **Negative results are reported without qualification.** This has already been rewarded
  by the mentor and is the differentiator for a solo entrant competing against 5-person
  teams — depth and rigour over volume.

---

## 8. Open design decision (currently under discussion)

Having sorted by `openDateTime`, **which prior trades constitute a trade's history?**

- all of the trader's prior trades across all campaigns, or
- only trades within the **same campaign**, or
- only trades that had already **closed** before the current trade opened

Each measures something different. The Stage 1 pivot (behaviour is campaign-specific, only
~10% trait-like) argues for a same-campaign window; a campaign is a self-contained 1-day
challenge with its own $5,000 balance and drawdown clock. This choice defines the boundary
of every sequential feature, so it is being settled before implementation.

---

## 9. Immediate priorities (3 days remaining)

| # | Task | Status |
|---|---|---|
| 1 | Rebuild combined dataset using `.xlsx` for campaigns 41 & 66 | pending |
| 2 | Equity-curve reconstruction from $5,000 + breach labeller (rules A/B/C, drawdown, target, trade-idea grouping) | pending |
| 3 | Resolve the history-window design decision | in discussion |
| 4 | Build first feature end-to-end (anti-martingale / size escalation after loss) with walk-forward check | pending |
| 5 | Replicate the pattern for remaining 4–7 features across behaviour types | pending |
| 6 | Write the 1–2 page brief, incorporating the two Stage 1 fixes | pending |

**Given the compressed timeline, the realistic strategy is depth over breadth:** hit the
minimum 5 features, validate them properly with CIs and walk-forward, and report failures
honestly — rather than producing 8 thinly-checked features. This aligns with C22's stated
preference ("We value careful work over a long list") and with what has already earned
positive feedback.

**Learning model note:** the student is working in apprenticeship mode — concepts explained
from first principles, one feature taken fully end-to-end before generalising, with the
goal of being able to defend every technical decision in review.
