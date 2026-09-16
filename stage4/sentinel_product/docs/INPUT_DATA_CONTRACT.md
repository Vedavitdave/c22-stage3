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

### The current trade's outcome is never read

`netProfit`, `closeDateTime`, `durationSec`, `slPrice` and `tpPrice` of the **trade being
scored** are outcome fields. They are used only for *prior* trades and for the post-campaign
outcome layer. The feature boundary refuses on their presence.

---

## 2. M1 XAUUSD market bars (REQUIRED)

One-minute bars covering the campaign's window. Columns: a timestamp, `open`, `high`, `low`,
`close` (volume ignored if present).

**Completed bars only.** A bar is visible to a trade at time `t` when `t_bar + 1min <= t`. The
in-progress minute is never used. This matters more than it sounds: admitting the in-progress
bar is minor for a breach-risk ranking and fatal for anything directional.

If the market file does not cover a trade's window, the market features are imputed with the
**frozen development medians** — never refitted — and the missingness is reported in the Model
Health tab.

---

## 3. User Data (OPTIONAL — identity review only)

`.xlsx`, e.g. `Campaign 74 Data 30 Mar 2026 Traders only (1D).xlsx`.

* **Scoring never requires it.** Every score, band and validation metric is identical with and
  without it.
* Only two columns are ever read: the account column and the email column. The reader is
  restricted to that column window — IP address, device ID, platform, device type, telegram
  username and challenge type are **never materialised**.
* The account column is resolved by an explicit alias table (`account`, `account_id`). If both
  are present, or neither, Sentinel refuses rather than guessing.
* Emails are never written anywhere. A salted person ID is used instead.
* Supplying it enables: the returning-vs-first-appearance cohort split, and the identity
  review flag.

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
