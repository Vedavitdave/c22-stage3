# Technical integration guide

## Install

```bash
cd stage4/sentinel_product
python3.10 -m venv .venv && . .venv/bin/activate     # Python 3.10.12
pip install -r requirements.txt                      # runtime
pip install -r requirements-dev.txt                  # tests
```

**Exact versions, not ranges.** Python 3.10.12 — the interpreter the frozen model's single
authorised validation ran on, per the immutable one-look log — with pandas 2.3.3,
numpy 2.2.6, scikit-learn 1.7.2, scipy 1.15.3, openpyxl 3.1.5, streamlit 1.64.0 and
plotly 7.1.0. Test tooling (pytest 9.1.1) is in `requirements-dev.txt` so the runtime contract
stays exactly what the product needs to run.

This matters more than it looks. The previous file described `streamlit>=1.40` and
`plotly>=5.20` as pinned. They are ranges, and a resolver landing on Plotly 5.x crashed the
post-campaign Account Risk Journey tab — invisibly, because the tests only ever ran under a
newer Plotly. `evidence/FRESH_ENV_PROOF.md` records twelve checks run inside an environment
built from these two files and nothing else.

The engine imports the frozen artefact and scorer from `stage4/innovation/sentinel/`, so the
product directory is **not** relocatable on its own — keep it inside the repository tree, or
carry the innovation directory with it.

---

## Python API

```python
import sys; sys.path.insert(0, "stage4/sentinel_product")
from sentinel_desk import score_campaign, verify_model, SentinelProductError

health = verify_model()          # raises before any scoring if a hash does not match

try:
    r = score_campaign(
        trades_path="…/Campaign 74 Data 30 Mar 2026 XAUUSD only (1D).csv",
        market_path="…/M1 XAUUSD.csv",
        user_data_path=None,             # optional; must be the SAME campaign as the trades
        user_data_history=None,          # optional; a folder or list of EARLIER campaigns
        as_of="2026-09-16 14:00:00",     # None = post-campaign evaluation over the full file
    )
except SentinelProductError as e:
    ...                                   # refusal: no partial scores exist
```

`r` is a `SentinelResult` dataclass:

```python
r.events r.queue r.summary r.audit r.health r.identity_review r.review r.pathways r.cohorts r.evaluation
```

`docs/OUTPUT_DATA_DICTIONARY.md` documents every field.

### Mode is a consequence of `as_of`

| `as_of` | mode | `summary["mode"]` |
|---|---|---|
| a timestamp | live shadow | `"live shadow (campaign in progress)"` |
| `None` | post-campaign evaluation | `"post-campaign evaluation (full file)"` |

The mode changes visibility and presentation only — it never changes a model number. A test
asserts that a trade present in both views scores identically to 1e-12 and lands in the same
band.

### Live mode is a contract, not a filter

Setting `as_of` does two things. Trades opened after the cutoff are dropped, **and** every
outcome field is nulled on any trade that had not closed by it: `closeDateTime`, `netProfit`,
`profit`, `reverseProfit`, `closePrice`, `durationSec`, `commission`, `swap`. Nothing
downstream can read a future outcome because the value is no longer on the panel.

Everything outcome-dependent then reports `NOT AVAILABLE UNTIL CAMPAIGN CLOSE` rather than a
zero: see the table in `OUTPUT_DATA_DICTIONARY.md`. Code that consumes `review` must therefore
treat `breach_proxy_hit` as **nullable** — `pd.NA`, not `False` — and check
`summary["outcome_availability"]` before computing anything from it.

```python
if r.summary["outcome_availability"] == "resolved from closed trades":
    hit_rate = r.review["breach_proxy_hit"].astype(bool).mean()
else:
    hit_rate = None          # the campaign has not closed; there is nothing to average
```

### Cohorts need COMPLETE history

`user_data_history` accepts a directory or a list of User Data files from campaigns strictly
earlier than the one being scored. Participants are linked by normalised email only, because
C22 reassigns account IDs every campaign.

The **validated** cohort is defined against the complete observable history — every campaign
from 33 through C−1 — so that is what it takes to emit `returning participant` and
`first appearance`. Anything less gets `observed previously in supplied history` and
`history incomplete — prior appearance unknown`, and the validated cohort evidence does not
apply to them. Code consuming cohorts should branch on the status rather than on the presence
of rows:

```python
st = r.summary["cohort_identity_status"]
if st["validated_cohort_available"]:
    ...                     # returning / first appearance, validated
else:
    missing = st["missing_campaigns"]      # name these to the user; do not infer a cohort
```

### Post-campaign mode verifies the campaign closed

`as_of=None` asserts a closed campaign. If unresolved rows remain, `outcome_availability`
becomes `"INCOMPLETE OUTCOMES"`, `evaluation` carries a status and no metrics, and every
outcome column is withheld — the same treatment as live mode, under a different word. Check
`r.summary["outcome_availability"] == "resolved from closed trades"` before deriving anything
from an outcome column.

---

## CLI

```bash
python score_campaign.py \
    --trades  "…/Campaign 74 … XAUUSD only (1D).csv" \
    --market  "…/M1 XAUUSD.csv" \
    --user-data "…/Campaign 74 … Traders only (1D).xlsx" \
    --user-data-history "…/user_data_archive" \
    --as-of   "2026-09-16 14:00:00" \
    --output-dir "$HOME/sentinel_out"
```

Writes:

| file | contents |
|---|---|
| `sentinel_event_scores.csv` | `events` — one row per trade |
| `sentinel_account_queue.csv` | `queue` — one current row per account |
| `sentinel_account_review.csv` | `review` — one row per account |
| `sentinel_campaign_summary.json` | `summary` |
| `sentinel_audit_record.json` | `audit` |
| `sentinel_identity_review.csv` | only when flags exist |

**Exit codes**

| code | meaning |
|---|---|
| `0` | scored |
| `2` | refused — the reason is printed and **no partial scores were produced** |

---

## Dashboard

```bash
./run_dashboard.sh          # or: python3 -m streamlit run dashboard.py
```

Local address, headless usage stats off. The dashboard computes no model number of its own; a
test scans its source and asserts it.

---

## Scheduling a shadow run

Sentinel is a batch scorer. A cron entry per campaign, or per fifteen minutes during a live
campaign, is the whole integration:

```bash
*/15 * * * * cd /path/to/stage4/sentinel_product && \
  python score_campaign.py --trades "$LIVE_TRADES" --market "$M1" \
    --as-of "$(date -u '+%Y-%m-%d %H:%M:%S')" \
    --output-dir "$HOME/sentinel_out/$(date -u +%Y%m%dT%H%M)" >> "$HOME/sentinel.log" 2>&1
```

Runs are independent and stateless. Alert acknowledgement is per-session state in the
dashboard and is deliberately not persisted anywhere.

### Market bars in a live schedule — a known timing limitation you must close

The frozen `market.attach` joins the newest bar whose timestamp is **strictly earlier** than
the trade (`t_bar < t_trade`); it does **not** enforce `t_bar + 1min <= t_trade`. A bar stamped
10:31 covers 10:31:00–10:31:59, so a trade opening at 10:31:20 is joined to the 10:31 bar — the
candle that contains it. If `$M1` is written with a partially-formed current minute, or is
rewritten in place as the minute completes, the frozen evaluation and this product **may attach
the final OHLC values of the candle containing the trade**. The affected frozen features are
`mkt_vol_30m` and `mkt_bar_age_min`; their frozen coefficients are small, but **the effect on
the validated PR-AUC has not been quantified**.

Two acceptable ways to close it before operational shadow use, either of which needs
appropriate revalidation afterwards:

* **Supply only fully closed candles.** At scoring instant `T`, `$M1` contains no bar with
  `t_bar + 1min > T`. This is the simpler option and is what the pilot should ask C22 for.
* **Enforce a completed-candle cutoff in the integration.** Truncate `$M1` to
  `t_bar <= T - 1min` before the call, e.g.

  ```bash
  CUTOFF=$(date -u -d '1 minute ago' '+%Y-%m-%d %H:%M:00' 2>/dev/null \
           || date -u -v-1M '+%Y-%m-%d %H:%M:00')
  awk -F, -v c="$CUTOFF" 'NR==1 || $1 <= c' "$M1" > "$M1_CUT"
  ```

Neither change is applied to the frozen feature construction here, and neither has been
revalidated. Until one is in place, treat every market-derived field in a live run as carrying
this limitation.

---

## Failure modes, and what they mean

| exception / symptom | cause | correct response |
|---|---|---|
| `SCHEMA ERROR … missing required column(s)` | the trade file's schema is not understood | fix the export; do not rename columns to get past it without checking semantics |
| `INPUT MISSING: no trades file at …` | path wrong | — |
| unparseable timestamp | the decision clock is untrustworthy | fix the source |
| unrecognised `side` value | direction not inferable | fix the source |
| campaign ambiguity | more than one campaign in one file | split the file |
| `BANNED FIELD AT THE FEATURE BOUNDARY: [...]` | an outcome, identity or compliance column reached the feature frame | this is a leakage guard. **Do not suppress it** |
| model hash mismatch | the artefact or scorer changed | stop. The validated model is not what is on disk |
| `IdentityError: … are BOTH present` | `account` and `account_id` both in User Data | resolve upstream; Sentinel will not guess |
| `USER DATA CAMPAIGN MISMATCH` | the User Data file is a different campaign from the trades | supply that campaign's own file |
| `USER DATA CAMPAIGN UNKNOWN` | the campaign is not in the filename | rename, or supply the right file |
| `HISTORICAL IDENTITY REFUSED: … STRICTLY EARLIER` | a current or future campaign was passed as history | remove it |
| `DUPLICATE HISTORICAL CAMPAIGN` | the same campaign twice | de-duplicate |
| `AMBIGUOUS ACCOUNT IDENTITY` | one account ID, two different emails | fix upstream; Sentinel will not pick by row order |
| `INVALID as_of` | the cutoff is not a readable timestamp | pass e.g. `"2026-09-16 14:00:00"` |

Every one of these raises **before** any score exists. There is no partial-result path, and
the dashboard surfaces the text verbatim.

### Schema evolution

C22 renamed `account` to `account_id` mid-programme. The reader resolves the account column
through an explicit alias table and refuses when both or neither are present. Add new aliases
to `ACCOUNT_COLUMN_ALIASES` in `stage4/innovation/identity.py` — never by loosening the check.

---

## Verifying an integration

```bash
python demo/run_demo.py          # synthetic end-to-end, no real data
python -m pytest tests -q        # 87 tests
```

The test suite covers the model hash chain, the leakage guards, the two-clock history, the
completed-bar rule, alert deduplication, the mode equivalence, the evaluation partition, the
privacy safeguards, the CSV round-trip, and every dashboard tab in both modes.

---

## Security, privacy and data handling

* **No network calls.** None exist in the application and a test greps the source for them.
* **Local only.** Everything runs where it is launched.
* **Write real outputs outside the repository.** Account-keyed results are never committed;
  every committed sample uses synthetic identifiers and RFC 2606 domains.
* **Emails are never written.** The identity path uses a salted person ID.
* **User Data is never required.** Scores are identical with and without it.
* Operational account IDs may be displayed locally so C22 can act on them. That is a display
  decision, not a storage one.

---

## Extending it safely

Things that are safe: new views over `SentinelResult`, new export formats, new context flags
(they are display-only), new predeclared cohorts agreed **before** looking at the data.

Things that invalidate the validation and must not be done quietly: refitting or retuning the
model, moving a band threshold, changing the abstention rule, adding or removing a feature,
changing the target definition, or adding a field to the feature frame. The hashes exist to
make each of these loud.
