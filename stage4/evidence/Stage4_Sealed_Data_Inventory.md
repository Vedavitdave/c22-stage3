# Stage 4 sealed-data inventory — Campaigns 67–82

Generated 2026-09-09T20:10:13.732612+00:00 by `stage4/code/make_sealed_inventory.py`.

**Campaigns 67–82 outcome seal: INTACT.** Only filenames, formats, sizes, SHA-256 hashes and header lines were read. No data row was loaded, no outcome was computed, and nothing here informed any Stage 4 design choice.

## User Trades — the Stage 4 evidence

| campaign | file | format | bytes | sha256 | header matches C33 |
|---|---|---|---|---|---|
| 67 | `Campaign 67 Data 07 July 2026 XAUUSD only (1D).csv` | csv | 382,608 | `c2a243fde553d15cac1db324ada2fefb7dc6b03efdee609a534fbba5e8e78f70` | yes |
| 68 | `Campaign 68 Data 10 July 2026 XAUUSD only (1D).csv` | csv | 439,235 | `01789766e2280a25454d5a045697807645dc1f2e04410a37f9e702d3d884fc2b` | yes |
| 69 | `Campaign 69 Data 14 July 2026 XAUUSD only (1D).csv` | csv | 439,191 | `18865cd07e6a92b4f65163d2484a702e602c6c984c9c5d4b0512d73e01f81b2a` | yes |
| 70 | `Campaign 70 Data 17 July 2026 XAUUSD only (1D).csv` | csv | 536,172 | `aceefc16a0a2e5dbb3747681ae11616be5d2e2ef3f74bf9834ce696dbe29bc44` | yes |
| 71 | `Campaign 71 Data 21 Jul 2026 XAUUSD only (1D).csv` | csv | 448,183 | `57741ec86f7ab88e7aa45f5894e3cc5a5dd9f01aaea8a19ac67279e32c22329e` | yes |
| 72 | `Campaign 72 Data 24 Jul 2026 XAUUSD only (1D).csv` | csv | 430,504 | `5b020256e46de0f8cbe6eaf29f06b4fd7117ec1619a36426a4c0d27e77942a01` | yes |
| 73 | `Campaign 73 Data 28 Jul 2026 XAUUSD only (1D).csv` | csv | 431,797 | `3b0b512973cd53e25a0579bdfa6fb9d5be52ae65fa23b9689eb753ac6d75c9b5` | yes |
| 74 | `Campaign 74 Data 31 Jul 2026 XAUUSD only (1D).csv` | csv | 475,301 | `4987697707b406fcdb9ff5030242ddd0663c4731499c9e80cbb245c6ea37dc84` | yes |
| 75 | `Campaign 75 Data 04 Aug 2026 XAUUSD only (1D).csv` | csv | 436,950 | `204a336d2c51ea1755227b50793733aed05f189313b18dee5b9883f84e0da402` | yes |
| 76 | `Campaign 76 Data 07 Aug 2026 XAUUSD only (1D).csv` | csv | 421,115 | `ba4d7725f06934617316104889384e382b4045d19b576827333df6d093ddcb7e` | yes |
| 77 | `Campaign 77 Data 11 Aug 2026 XAUUSD only (1D).csv` | csv | 564,098 | `a96d2cf4df36a6c9a5a7727d026aee3ce63da6e59247db9dfeb8951ecfb5b534` | yes |
| 78 | `Campaign 78 Data 14 Aug 2026 XAUUSD only (1D).csv` | csv | 558,931 | `5d9af1870e7971be48566484fc8c56aed7858a23d2beb2a10ba72f42277e2572` | yes |
| 79 | `Campaign 79 Data 18 Aug 2026 XAUUSD only (1D).csv` | csv | 453,293 | `7545a56729d5093771e672640f2f021dfb44cea3fcbeca215a5d832fa24d15dd` | yes |
| 80 | `Campaign 80 Data 21 Aug 2026 XAUUSD only (1D).csv` | csv | 441,121 | `abcf9d8014c345e04e6e62942713b17d65c7beaca4e6517eaae054da52e9e16e` | yes |
| 81 | `Campaign 81 Data 25 Aug 2026 XAUUSD only (1D).csv` | csv | 361,163 | `33ced037611c11c56dafa07b7de8e559eeb952018e921fe03cc387c952379177` | yes |
| 82 | `Campaign 82 Data 28 Aug 2026 XAUUSD only (1D).csv` | csv | 358,202 | `0ff18de8cf0181a6c5c5f047f39cb3df925417fbb1560a7def9de730d09585b8` | yes |

All 16 of 16 headers are byte-identical to campaign 33's:

```
accountId,instrument,lotSize,closeTradeId,positionId,closeOrderId,openOrderId,durationSec,openDateTime,closeDateTime,profit,reverseProfit,netProfit,commission,swap,amount,openPrice,closePrice,slPrice,tpPrice,side,currency,openTradeCrossPrice,closeTradeCrossPrice,userGroupId
```

All sixteen files are `.csv`. Unlike campaigns 41 and 66 there is no `.xlsx` re-issue, so the account-identifier integrity of these files cannot be verified before authorisation. The Stage 4 loader carries a fail-closed runtime guard for it (protocol §11).

## User Data (Traders) — OUT OF SCOPE for Stage 4 modelling

Inventoried by filename, size and hash only. Headers were not read: this folder carries direct identifiers and no documented modelling need arose.

| campaign | file | format | bytes | sha256 |
|---|---|---|---|---|
| 67 | `Campaign 67 Data 07 July 2026 Traders only (1D).csv` | csv | 33,144 | `129ec13ca75f6627d34edef65857d0cf7dfb91b17594ff28d2dceb15c7105d84` |
| 68 | `Campaign 68 Data 10 July 2026 Traders only (1D).xlsx` | xlsx | 29,236 | `1371103d3db0b7c051c62252041185230d1501528f49e4f459653027723d28da` |
| 69 | `Campaign 69 Data 14 July 2026 Traders only (1D).xlsx` | xlsx | 28,960 | `ce54da9f1f8face28c13cb881d29364c95a0c7772fe87f471c4e043ae9fbe315` |
| 70 | `Campaign 70 Data 17 July 2026 Traders only (1D).xlsx` | xlsx | 29,061 | `1cc2032a6299336ab532b8f7d6810d269c0814f2c4dffcfee358f56f9205672b` |
| 71 | `Campaign 71 Data 21 Jul 2026 Traders only (1D).xlsx` | xlsx | 29,077 | `0f9d03c32f9797d37a6e70ffb4b561913d5802af2353c7469e9f0b086d8e7d15` |
| 72 | `Campaign 72 Data 24 Jul 2026 Traders only (1D).csv` | csv | 33,134 | `10c634fd655f31b5de9f7921c319e72bc9b3d4a623b0b6a5db432faa13770ae7` |
| 73 | `Campaign 73 Data 28 Jul 2026 Traders only (1D).xlsx` | xlsx | 28,320 | `f336bed255593ccb243433547a5934edade3c28100599d04d2d5954e577e34e6` |
| 74 | `Campaign 74 Data 31 Jul 2026 Traders only (1D).xlsx` | xlsx | 27,885 | `e0373551c91dd1d1eef3fb906717286e73b8b4246b1a0c75f774c0fa86c699e2` |
| 75 | `Campaign 75 Data 04 Aug 2026 Traders only (1D).xlsx` | xlsx | 28,195 | `12788ca9187beab09796790adacd9659297cb69c9b54b395fd1cf29aed3dcd8d` |
| 76 | `Campaign 76 Data 07 Aug 2026 Traders only (1D).xlsx` | xlsx | 28,548 | `7598a39887aa9a5ed6a5ab865a43804dfce27ec0636b0ca0a2fca4c312b77626` |
| 77 | `Campaign 77 Data 11 Aug 2026 Traders only (1D).csv` | csv | 33,113 | `dfa730087e47cf14629c04a4dda1f42557d57e0ed6c08e88c60d0251b36b937c` |
| 78 | `Campaign 78 Data 14 Aug 2026 Traders only (1D).xlsx` | xlsx | 48,396 | `7491946a43c686b78538f5d0b2306e6d9e0b5176e39aeff9078b94f987133c9c` |
| 79 | `Campaign 79 Data 18 Aug 2026 Traders only (1D).xlsx` | xlsx | 48,378 | `0d5e87f25bcfda6b7876ed9ba9357eea9c9d5555a8457ef76bbfc2ee7d873706` |
| 80 | `Campaign 80 Data 21 Aug 2026 Traders only (1D).xlsx` | xlsx | 176,032 | `cdc46e384f8107b95472a8e7ec988017d7c6a9d845ef5ace99b645cc3b12bc47` |
| 81 | `Campaign 81 Data 25 Aug 2026 Traders only (1D).xlsx` | xlsx | 175,108 | `c748c4f81bc7fa4a9e73716095f39f048f291794f560f1a040bd1b2021a840ad` |
| 82 | `Campaign 82 Data 28 Aug 2026 Traders only (1D).xlsx` | xlsx | 122,609 | `1f84d01cb37da0228c2b8e46ecc5706654f58126722ff4c83b61acc98b3cbf0d` |

## Market data — not sealed (prices only)

| file | bytes | sha256 | header |
|---|---|---|---|
| `M1 XAUUSD C33 to C82.csv` | 12,734,583 | `7f27948f0a04f4ed7df2bdd277d3119075cc60069f0747e35c5d749066fe8063` | `t,Open,High,Low,Close` |

No account, size, outcome, SL/TP or campaign field. Inspecting it does not touch the seal, and it cannot validate the strategy on its own.
