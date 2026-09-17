# Input data contract

Sentinel reads **at most three** files. Two are required. Everything is read locally; nothing
is uploaded anywhere.

---

## 1. User Trades — one campaign (REQUIRED)

One campaign per file. `.csv` or `.xlsx`. Typical C22 name:
`Campaign 74 Data 30 Mar 2026 XAUUSD only (1D).csv`.

### Required columns

| column | type | used for |
|---|---|---|
| `accountId` | string | grouping, never a feature |
| `openDateTime` | timestamp | the decision clock — everything is anchored here |
| `closeDateTime` | timestamp | the **history** clock only (resolved prior trades) |
| `amount` | number | position size in lots |
| `side` | `buy` / `sell` | direction, and the SL/TP geometry |
| `openPrice` | number | entry |
| `netProfit` | number | prior-trade outcomes and the realised-equity proxy |
| `slPrice` | number | stop geometry of **prior** trades |
| `tpPrice` | number | target geometry of **prior** trades |
| `durationSec` | number | prior-trade resolution |

A missing required column is a **refusal**, not a warning:

```
SCHEMA ERROR in <file>: missing required column(s) ['side']. Found [...].
Refusing to score a file whose schema is not understood.
```

### Refusal conditions

| condition | why |
|---|---|
| file not found | nothing to score |
| a required column is missing | the schema is not understood |
| a timestamp does not parse | the decision clock cannot be trusted |
| an unrecognised `side` value | direction is not inferable |
| more than one campaign in the file | the campaign is ambiguous |
| a banned field reaches the feature frame | leakage guard, strict on presence |

Every one of these produces **no partial scores**. The dashboard shows the refusal text
verbatim.

### Open trades: the columns are required, the values are not

The column names above are the contract and must be **present**. Their values may be **null**
on a trade that has not closed yet, which is the normal state of a live campaign:

`closeDateTime` · `netProfit` · `profit` · `reverseProfit` · `closePrice` · `durationSec` ·
`commission` · `swap`

A null in any of these means **not yet known**. Sentinel never turns one into a zero and never
treats an unclosed trade as a closed one:

* an open trade is still **scored** — its features come from prior *resolved* trades and from
  the market bar history, both of which exist (see the bar-anchoring limitation in §2);
* it contributes **no history** to any later trade, because history requires a strict prior
  close;
* it contributes **nothing to realised equity** — the breach proxy is built from resolved
  trades only, and the account's row reports `unresolved_trades` so the gap is visible rather
  than silently absorbed;
* if an account has *no* resolved trade yet, every row ABSTAINs — unknown, not safe.

A null `openDateTime` is a different matter and remains fatal. A trade whose entry time is
unknown cannot be placed in the replay at all, so the file is refused.

Removing one of these columns entirely is also refused — a missing column is a schema you do
not understand, and guessing that "absent" means "zero" is exactly the failure this contract
exists to prevent.

### The current trade's outcome is never read

`netProfit`, `closeDateTime`, `durationSec`, `slPrice` and `tpPrice` of the **trade being
scored** are outcome fields. They are used only for *prior* trades and for the post-campaign
outcome layer. The feature boundary refuses on their presence.

---

## 2. M1 XAUUSD market bars (REQUIRED)

One-minute bars covering the campaign's window. Columns: a timestamp, `open`, `high`, `low`,
`close` (volume ignored if present).

**Bar anchoring — a known live-time timing limitation.** The frozen `market.attach` joins the
newest bar whose timestamp is **strictly earlier** than the trade (`t_bar < t`). It does **not**
enforce `t_bar + 1min <= t`. A bar stamped 10:31 covers 10:31:00–10:31:59, so a trade opening at
10:31:20 is joined to the 10:31 bar — the candle containing it. The frozen evaluation and this
product may therefore attach the **final OHLC values of the candle containing the trade** when
the trade occurs after that candle's timestamp but before the minute closes. The affected frozen
features are `mkt_vol_30m` and `mkt_bar_age_min`; their frozen coefficients are small, but the
effect on the validated PR-AUC **has not been quantified** — no sensitivity analysis exists, and
none can be produced without reopening the spent holdout.

**What C22 should supply.** Before operational shadow use, either provide only **fully closed**
candles at each scoring instant — i.e. at scoring time `T`, no bar with `t_bar + 1min > T` — or
enforce a completed-candle cutoff in the integration, followed by appropriate revalidation. If
the file is supplied as a completed-bar history after the fact, this limitation does not arise
for that run.

If the market file does not cover a trade's window, the market features are imputed with the
**frozen development medians** — never refitted — and the missingness is reported in the Model
Health tab.

---

## 3. User Data — current campaign (OPTIONAL — identity review and cohort labelling)

`.xlsx`, e.g. `Campaign 74 Data 30 Mar 2026 Traders only (1D).xlsx`.

* **Scoring never requires it.** Every score, band and validation metric is identical with and
  without it.
* Only two columns are ever read: the account column and the email column. The reader is
  restricted to that column window — IP address, device ID, platform, device type, telegram
  username and challenge type are **never materialised**.
* The account column is resolved by an explicit alias table (`account`, `account_id`). If both
  are present, or neither, Sentinel refuses rather than guessing.
* Emails are never written anywhere. A salted person ID is used instead.
* It must belong to the **same campaign as the trades file**. Sentinel infers the campaign
  from the filename and refuses a mismatch — C22 reassigns account IDs every campaign, so
  pairing one campaign's accounts with another's identities would link unrelated people.
* Supplying it enables the identity review flag, and — together with the historical input
  below — the returning-vs-first-appearance cohort split.

---

## 4. Historical User Data (OPTIONAL — cohort labelling only)

A directory, or a list of User Data files, from campaigns **strictly earlier** than the one
being scored. Passed as `user_data_history` in the API, `--user-data-history` on the CLI, or
the *Historical User Data* box in the dashboard sidebar.

**Why it is needed at all.** C22 confirmed that account IDs are randomly reassigned each
campaign. Identity therefore cannot travel on an account ID; the only honest cross-campaign
link is the normalised email address. And one current-campaign file cannot establish that a
participant appeared before — it contains no earlier campaign for them to have appeared in.

### The completeness rule

The **validated** cohort — `returning participant` versus `first appearance` — is defined
against C22's **complete observable history**: every campaign from **33** (where the
observable history begins) through **C−1**. "First appearance" is a claim about all of it.

Supplying a partial window does not license that claim. If campaign 40 is missing and the
participant traded in campaign 40, calling them a first appearance is simply false — and
false in the direction that flatters the product, because the validation evidence attaches
performance numbers to that label.

So Sentinel reports two different things:

| history supplied | labels emitted | validated cohort evidence |
|---|---|---|
| every campaign 33 … C−1 | `returning participant` / `first appearance` | applies |
| some campaigns missing | `observed previously in supplied history` / `history incomplete — prior appearance unknown` | **does not apply** |
| none | no cohort at all — reported unavailable | — |

`summary["cohort_identity_status"]` always reports `expected_campaigns`,
`supplied_campaigns`, `missing_campaigns`, `history_start`, `history_end`,
`history_complete` and `validated_cohort_available`, so a reader can see exactly what the
label rests on. The dashboard names the missing campaigns on screen.

### Account-to-email ambiguity

One account ID mapped to two **different** valid emails is refused
(`AMBIGUOUS ACCOUNT IDENTITY`) rather than resolved. "Last row wins" would assign a person's
identity by row order, which silently merges one participant's history into another's.
Identical duplicate rows are a data-entry artefact, not an ambiguity: they are collapsed and
counted in `duplicate_identity_rows_collapsed`.

| condition | behaviour |
|---|---|
| campaign cannot be inferred from the filename | **refused** — `USER DATA CAMPAIGN UNKNOWN` |
| a campaign earlier than 33 | **refused** — outside the observable history |
| an account ID mapped to two different emails | **refused** — `AMBIGUOUS ACCOUNT IDENTITY` |
| some campaigns in 33 … C−1 absent | accepted, but the **validated** cohort is withheld |
| a file from the current campaign, or a later one | **refused** — history is strictly earlier |
| the same campaign supplied twice | **refused** — `DUPLICATE HISTORICAL CAMPAIGN` |
| a listed file does not exist | **refused** — `USER DATA HISTORY MISSING` |
| a directory containing no User Data file | **refused** — `USER DATA HISTORY EMPTY` |
| not supplied at all | cohort reported **unavailable**, never guessed |

Both the `account` and `account_id` spellings are accepted — C22 confirmed the latter is a
rename of the former, and a file carrying both is refused rather than guessed at.

Emails are normalised and hashed with a salt generated fresh for each call, used only for a
set-membership test, and never returned, displayed or persisted. The only thing that leaves
the cohort layer is `{account_id: "returning participant" | "first appearance"}`, keyed by the
current campaign's own account ids.

---

## What Sentinel never asks for and never uses

Compliance status, linked-account counts, IP addresses, device IDs, telegram usernames,
platform, device type, challenge type, and any current-trade outcome field. These are banned
at the feature boundary on presence, not on use.

---

## For the shadow pilot

One additional input is needed and it does not exist in the trade files: **C22's official
automatic breach record and timestamp** per account-campaign. Sentinel was validated against a
realised-equity proxy because that is the only outcome reconstructible from trade data. The
pilot exists to replace the proxy with the real label.
