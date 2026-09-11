# Campaigns 67-82 — metadata counts (accountId only)

Generated 2026-09-11T07:02:39.382160+00:00 by `stage4/code/count_sealed_metadata.py`.

## Authorisation

C22, 10 September 2026, answering our question about the total number of trade rows and unique accounts across Campaigns 67–82, ideally by campaign:

> "Yes that's correct. The new data is already uploaded into the respective folders."

Vedavit authorised this one narrowly limited counting operation on that basis. It is **not** authorisation to run the strategy or inspect outcomes.

## Exactly what was accessed

| | |
|---|---|
| column read | `accountId` — and nothing else |
| campaign source | the **filename**, never a row |
| columns refused | all 24 others, including `amount`, `openDateTime`, `closeDateTime`, `openPrice`, `closePrice`, `slPrice`, `tpPrice`, `profit`, `netProfit`, `reverseProfit`, `commission`, `swap`, `durationSec` |
| identifiers | hashed on read (truncated SHA-256); no raw id retained, displayed or written |
| modelling code reached | none — this script imports no loader, feature builder, strategy or seal-authorisation path |

## Counts

| campaign | trade rows | unique accounts |
|---|---|---|
| 67 | 1,673 | 276 |
| 68 | 1,919 | 323 |
| 69 | 1,903 | 312 |
| 70 | 2,346 | 330 |
| 71 | 1,943 | 322 |
| 72 | 1,882 | 318 |
| 73 | 1,885 | 337 |
| 74 | 2,065 | 354 |
| 75 | 1,904 | 343 |
| 76 | 1,833 | 338 |
| 77 | 2,504 | 291 |
| 78 | 2,499 | 287 |
| 79 | 2,005 | 280 |
| 80 | 1,950 | 229 |
| 81 | 1,596 | 213 |
| 82 | 1,591 | 193 |
| **TOTAL 67–82** | **31,498** | **500** |

Per-campaign account counts sum to more than the total because accounts recur across campaigns — the total is the count of DISTINCT accounts across all sixteen.

## What was NOT done

- No outcome, price, size, timestamp, SL/TP or P&L field was read.
- No 1.3× gate, prior-loss state, coverage, selected-trade set, effect, p-value or strategy result was calculated.
- The User Data (Traders) folder was not accessed.
- The Stage 4 holdout loader remains sealed and was not used.

**Campaigns 67–82 outcome seal: INTACT.** No outcome, summary, effect or statistic from these campaigns has been viewed, retained, or used.
