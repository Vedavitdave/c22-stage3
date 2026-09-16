# Submission manifest — C22 Sentinel

Generated 2026-09-16 02:54:01 UTC by `evidence/make_manifest.py`. Every shipped file with its SHA-256. This manifest necessarily excludes itself.

* product version — `sentinel-risk-product-1.1.0`
* model version — `sentinel-risk-model-1.0.0`

---

## The frozen model — verified before every scoring run

These four hashes are pinned in `sentinel_desk/engine.py`. A mismatch in any one of them raises before a single score is produced.

| what | sha256 |
|---|---|
| model block | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` |
| artefact self-hash | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |
| artefact file (`stage4/innovation/sentinel/sentinel_model_v1_1.json`) | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| scorer source file | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` |

Verified at generation time: **all four match**.

---

## Immutable upstream evidence — not produced by this product

| file | sha256 |
|---|---|
| `stage4/innovation/onelook/onelook_run/ONELOOK_RESULT.json` | `55d67573b67bbc6b70c6ae24672ffacb45aa28e59c75912642422463318f2432` |
| `stage4/innovation/onelook/onelook_run/ONELOOK_LOG.txt` | `e9196f2baf2f171765e889cada9c1ddb88e7a333034b32a91c9f9e72ab4ab11b` |
| `stage4/innovation/onelook/attempt_1_SCHEMA_FAILURE_NOT_A_RESULT/ONELOOK_FAILURE.txt` | `900ad38ae6c517c7996dbf610217720302bc550214b7d6967cc32a3053924de1` |

The Campaigns 67–82 one-look evaluation was run once, under a spent seal. This product reads its published numbers and recomputes none of them. Campaigns 67–82 were not rerun, reanalysed, subgrouped or retuned for this build.

---

## Engine

| file | bytes | sha256 |
|---|---|---|
| `sentinel_desk/__init__.py` | 439 | `b1c128d2264c4bc68c7c6569c703c66d41e499548b006e156a51cb547ff0dcb3` |
| `sentinel_desk/engine.py` | 48,684 | `06b74a6e26391222f14e4fbd32757442ebff862e5ce5796f99d18511b44d4b82` |

## Interfaces

| file | bytes | sha256 |
|---|---|---|
| `dashboard.py` | 32,410 | `0cd9d4ed9442fc4255e84f461f4d424a83c94815784c6e28d7a68e74d763cd92` |
| `score_campaign.py` | 3,483 | `3ca9ee7e0b0ce38ed021be0670a854bb35e9764b951ddf3f4ac80e8b6667816c` |
| `run_dashboard.sh` | 326 | `4ec6863faa0a67ebf89e01a1b4ace27ad4be0b98d764b339c814cc892504195f` |
| `requirements.txt` | 208 | `7346e61bcebc3be65407c6c9f12b799b5b425a1dbd8d6c1b899292b5efa8d3c2` |
| `README.md` | 5,179 | `e40e2d6594e3dcd45addcc9d070867a16442b18e0ac7ef24962cf00e64f5f25b` |

## Documentation

| file | bytes | sha256 |
|---|---|---|
| `docs/ARCHITECTURE.md` | 5,597 | `b5052a2492cbd42a5fc7f9bb27f9219ed14984dcbac4d52093da2c464545705a` |
| `docs/BUSINESS_USER_GUIDE.md` | 6,407 | `e7372c830375a142ad65ef9f68ad2a7146f289062485e4e7f780a46f6963034a` |
| `docs/C22_Sentinel_Shadow_Pilot.md` | 7,267 | `eb86ee498efad896290cbdf29039bf47d2fbf3e62248c30a189b0b9b43f1aa83` |
| `docs/CHANGELOG.md` | 3,721 | `42a6cb64b599dacbdf1f87419fa881a764fd8e8432c8d59ec381a0a45af16049` |
| `docs/INPUT_DATA_CONTRACT.md` | 4,126 | `9871697603b6807d5881e6824a543488e3062cbd10db5f4839156dcd8c5da68d` |
| `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md` | 6,019 | `be8b3c4a23ce0b858d5384f684911967eed9871df992feed5a3ae7dd900aa098` |
| `docs/MODEL_CARD.md` | 7,579 | `a71294bba68cdd67e5d4135af26b7b688220e936607372985e87131695bf1689` |
| `docs/OUTPUT_DATA_DICTIONARY.md` | 8,160 | `4e998289a6b0562e9d7a01aaa82b8dedf924b081898100ebf64d1b36d07f4399` |
| `docs/TECHNICAL_INTEGRATION_GUIDE.md` | 6,503 | `6c8ffe3b1a6480db6c0912de1fb9d8ba2d9984d9c1103fb4651aa5c461518350` |

## Tests

| file | bytes | sha256 |
|---|---|---|
| `tests/test_dashboard_tabs.py` | 12,892 | `a31ec2fe824ca78d018689fc3726e6c9dc13494bc64b52a4f0baa4237b0a7f03` |
| `tests/test_sentinel_product.py` | 24,990 | `6bdb56c35873109ae6d08e680d1bf6a4eed85b3ce7a6cdbd5192b3afafcbb91d` |

## Synthetic demonstration

| file | bytes | sha256 |
|---|---|---|
| `demo/make_synthetic.py` | 5,498 | `1b952dea207d7c1fd7e0ebbd0357ac14e5c7266a884bf16988055886e1fb20a1` |
| `demo/run_demo.py` | 7,254 | `54bd72c5ec1c42dead53088d0882e78a1f61c40bcb9d3c87f06b322a5ce33ece` |
| `demo/synthetic_campaign/BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` | 6,656 | `ffc744d1526a88275483180eb309ad2e0f14d5ee2f63d84e004be9bb437a0d05` |
| `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 Traders only (1D).csv` | 301 | `0db68e9b99cc15c58fe396bd70732649886fd900da3b9af8bc6b766d1e31df72` |
| `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` | 6,820 | `e1480ef06fac99ee3152bad907e9480c98c292c95d262eb6eee3f31c80a5bcce` |
| `demo/synthetic_campaign/M1_XAUUSD_synthetic.csv` | 90,039 | `e79dce3101e5585b80356db61e0b8325c285a7f3b8fbd6606f84d9a3a82a87ff` |

## Evidence

| file | bytes | sha256 |
|---|---|---|
| `evidence/DEMO_TRANSCRIPT.txt` | 5,855 | `f0b025ce1aff9ac29b295efcdad41058224dae858360ea5b463a01a86c9f60e1` |
| `evidence/TEST_RESULTS.md` | 4,480 | `26a5d3960820a2b11aa98f61575867c29265cac9d659d1c09b12eee5b94d4dc3` |
| `evidence/VISUAL_VERIFICATION.md` | 3,355 | `1f46ee21d3773582c5632a38242da92efc57ff702a24784a4d0b94aaf412baa1` |
| `evidence/make_manifest.py` | 5,529 | `a5dddb3280feb5b1fd0de82e0b21b5e9332c14eba43f22069e949262b21feb45` |
| `evidence/make_visual_verification.py` | 7,722 | `aff7b8627513806acc0d4f6fac2b17802f6d6631bfab70e748650a52599ef583` |

---

## Verify this manifest

```bash
cd stage4/sentinel_product
python evidence/make_manifest.py     # regenerates; the diff should be empty
sha256sum sentinel_desk/engine.py    # spot-check any row
```

29 files listed, excluding `__pycache__` and this manifest.
