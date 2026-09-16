# C22 Sentinel — Pre-Breach Early Warning and Campaign Intelligence

**Validated prototype ready for C22 shadow-mode evaluation.**

C22's existing system detects a breach **when it occurs** — max-drawdown enforcement is
automatic and remains the official source of truth. The trade information Sentinel needs is
available **during** a campaign. Sentinel therefore ranks accounts by breach risk *before* a
breach occurs, and explains why.

Sentinel changes no account treatment. It terminates nothing, alters no leverage, changes no
routing, and never decides whether a breach occurred.

---

## Two modes, one frozen model

| Mode | When | What it answers |
|---|---|---|
| **Live shadow** | campaign in progress, with an `as_of` cutoff | *Which accounts are at risk right now, and why?* |
| **Post-campaign evaluation** | campaign closed, full file | *Did the warnings actually warn?* |

The mode never changes a model number — a test asserts that the same trade scores identically
in both modes.

**Live mode is a contract, not a filter.** Setting `as_of` drops trades opened after the
cutoff *and* blanks every outcome field — profit, close price, close time, duration,
commission, swap — on any trade that had not closed by it. Nothing downstream can read a
future outcome, because the value is no longer there. Everything outcome-dependent then
reports **NOT AVAILABLE UNTIL CAMPAIGN CLOSE**: the breach proxy, realised equity, lead times,
breach rates and the whole evaluation scorecard. Withheld, never zeroed — "not yet known" is
not "did not happen".

---

## Quickstart

**Runtime: Python 3.10.12**, with every package pinned to an exact version in
`requirements.txt`. That is the runtime the frozen model was validated on — the immutable
one-look record says so in its own log — so it is the runtime the product pins. See
`docs/MODEL_CARD.md` for why this is 3.10.12 and not the repository root's 3.11.15.

```bash
cd stage4/sentinel_product
pip install -r requirements.txt                 # runtime
pip install -r requirements-dev.txt             # tests, optional

# 1. See it work on synthetic data — no real campaign file needed
python demo/run_demo.py

# 2. Launch the dashboard
./run_dashboard.sh            # or: streamlit run dashboard.py

# 3. Score a real campaign from the command line
python score_campaign.py \
    --trades "/path/to/Campaign NN Data ... XAUUSD only (1D).csv" \
    --market "/path/to/M1 XAUUSD.csv" \
    --user-data "/path/to/Campaign NN ... Traders only (1D).xlsx" \
    --user-data-history "/path/to/earlier_campaigns_user_data" \
    --as-of  "2026-09-16 14:00:00" \
    --output-dir "$HOME/sentinel_out"     # OUTSIDE this repository
```

```python
# 4. Or from Python
from sentinel_desk import score_campaign
r = score_campaign(trades_path=..., market_path=..., as_of="2026-09-16 14:00:00",
                   user_data_history="/path/to/earlier_campaigns_user_data")
r.queue      # one current row per account, Critical first
r.evaluation # mode-2 warning statistics; in live mode, a status and no metrics
```

**Write real outputs outside this repository.** Account-keyed results are never committed;
everything committed here uses synthetic identifiers.

---

## What it produces

* **Live shadow queue** — one current row per account, Critical first, with the top model
  drivers, behavioural context flags and a review note. Alerts fire on the upward crossing
  into Red or Critical only: an account that stays Critical for forty trades is one alert.
* **Account risk journey** — the score trajectory with band thresholds, the alert points and
  the breach-proxy line, so the warning time is visible.
* **Campaign evaluation** — warning coverage, late alerts, false alerts per proxy caught and
  median lead time, all counted in **accounts**.
* **Failure pathways** — the declared behavioural conditions present at each account's first
  high-risk trade. Descriptive, not causal.
* **Cohort comparison** — predeclared cohorts only (band, coverage, and returning vs first
  appearance). Participants are linked across campaigns by **normalised email and nothing
  else**, because C22 reassigns account IDs every campaign. The **validated** split is
  defined against the complete observable history — every campaign from 33 through C−1 — and
  is emitted only when all of it is supplied. A partial window gets weaker labels that say so,
  with the missing campaigns named; no history at all reports the cohort unavailable. Nothing
  is guessed, and no cohort is invented from the data in front of us.
* **Model health & evidence** — hash verification, guard outcomes, band-mix drift, and the
  fixed Campaigns 67–82 validation numbers.
* **Pilot & intervention framework** — the shadow-first rollout and the intervention options
  a pilot could evaluate later, under separate governance.

---

## Three things to know before reading any score

1. **The score is a RANKING, not a probability.** `class_weight=balanced` inflates predicted
   values, which is why the bands are quantile-defined.
2. **The target is a realised-equity PROXY** — account-campaign realised equity falling below
   $4,800 after a trade opens — **not** C22's official platform breach event.
3. **ABSTAIN means unknown, not safe.** An account with no resolved history in the campaign
   is the one you know least about — and so is a blank outcome in live mode, or a
   `history incomplete` cohort label.

Approximately 30–38% of Red/Critical alerts in validation arrived too late to act on, and the
median Critical warning was about 6 minutes. `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md` is not
optional reading.

---

## Documentation

| Document | For |
|---|---|
| `docs/ARCHITECTURE.md` | how the pieces fit together |
| `docs/INPUT_DATA_CONTRACT.md` | what C22 must supply |
| `docs/OUTPUT_DATA_DICTIONARY.md` | every column Sentinel emits |
| `docs/MODEL_CARD.md` | the frozen model, its training, validation and limits |
| `docs/BUSINESS_USER_GUIDE.md` | working the queue, no code |
| `docs/TECHNICAL_INTEGRATION_GUIDE.md` | API, CLI, embedding, failure modes |
| `docs/C22_Sentinel_Shadow_Pilot.md` | the two-week shadow pilot and its KPIs |
| `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md` | what this must not be used for |
| `docs/CHANGELOG.md` | version history |
| `evidence/FRESH_ENV_PROOF.md` | the product proven in an environment built from the pins alone |
| `docs/SUBMISSION_MANIFEST.md` | file inventory with SHA-256 |

---

## Privacy and locality

Runs entirely on the machine it is launched on. There is no network call anywhere in this
application and a test asserts it. Scoring never requires User Data; the optional identity
review is separate from the model, cannot change any score, band or validation metric, and is
**pending C22 policy interpretation**.

## Tests

```bash
python -m pytest tests -q   # 168 tests: engine, live-mode contract, cohort completeness,
                            # chart compatibility, safeguards, and every dashboard tab in
                            # both modes
```
