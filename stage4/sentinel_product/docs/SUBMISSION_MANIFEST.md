# Submission manifest — C22 Sentinel

Generated 2026-09-17 19:09:04 UTC by `evidence/make_manifest.py`. Every shipped file with its SHA-256. This manifest necessarily excludes itself.

* product release — `1.1.3`
* product version (field inside the frozen artefact) — `sentinel-risk-product-1.1.0`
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
| `sentinel_desk/__init__.py` | 608 | `fff612f06b1371365a843b86f5a9976e249a22a6eca89bf0eb36b9a357b8880d` |
| `sentinel_desk/engine.py` | 78,201 | `c9b258ab793e8fc05d91da2db3abaccce4371e95657d7c400c151b0fcc3eb51a` |
| `sentinel_desk/canonical.py` | 5,764 | `dd55d4dc84357164f1ae00025d9c3376bc974c8b64cceb1012faa958e544a0b7` |
| `sentinel_desk/charts.py` | 2,555 | `6e8d60f975aaad99b4bc874d44d5877b898e6932840eb3c28b6682b549390a8f` |

## Interfaces

| file | bytes | sha256 |
|---|---|---|
| `dashboard.py` | 43,014 | `567f6bd218453eedf2d2429c0827d72270f4cbbcc3b76100dc31af566f4362cd` |
| `score_campaign.py` | 4,856 | `bc863f81ecf23e21b557d07c2866ed477f27758b90b47e916a4486a66f00486b` |
| `run_dashboard.sh` | 326 | `4ec6863faa0a67ebf89e01a1b4ace27ad4be0b98d764b339c814cc892504195f` |
| `requirements.txt` | 1,085 | `6a5855e8d83c6fb6ef0597120105f7c0712e354dceab137021a4793bcb9b4342` |
| `requirements-dev.txt` | 325 | `788351849c621699f041ca41da36dafb44c2ac17ad33fc8e1c545bec73556946` |
| `README.md` | 7,095 | `831e2fb16949768a993375fc795254101c9152dd509d52eea0f95b3c1bde2243` |

## Documentation

| file | bytes | sha256 |
|---|---|---|
| `docs/ARCHITECTURE.md` | 10,019 | `a3e1f2150afc83b1ca881c579049fe1080ced1138b9d19264b454a93114104b2` |
| `docs/BUSINESS_USER_GUIDE.md` | 9,819 | `aa9fb7aef5e80fdf82da8f0aa783c2d1cbcdc3ff8109ff09bdb8c5b9d856a4d0` |
| `docs/C22_Sentinel_Shadow_Pilot.md` | 9,376 | `5aaab8ad85efddb62b48136632a185e0581cd0252d25214e8dffcffa76319d61` |
| `docs/CHANGELOG.md` | 18,015 | `199fe517122a95699a00859a5cf85a5475ac4fb8b009a565f792409d317ede87` |
| `docs/INPUT_DATA_CONTRACT.md` | 10,668 | `169f4ff4159616184ee783e2c35e96c05cf990e46098239588b45a0068f2a43f` |
| `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md` | 9,037 | `3898bae18035900169a28e72c2e436f2c15f414c1922bc173d74d3e10a153540` |
| `docs/MODEL_CARD.md` | 11,814 | `d4c15b4ce458b883a55414f27c75d59b77ce22b20c716b3e8127dcdc8bfc8f5c` |
| `docs/OUTPUT_DATA_DICTIONARY.md` | 13,117 | `0df3929ae52e9227c2a1505b3a501da2292c1daa7582411a734fdf86f21e25f0` |
| `docs/TECHNICAL_INTEGRATION_GUIDE.md` | 12,161 | `8d839e44cf1a52d0a5d6bfcfef5b3aaecbe4f2c917c5040fd85a657fee03e401` |

## Tests

| file | bytes | sha256 |
|---|---|---|
| `tests/conftest_synth.py` | 5,728 | `24d5d159bf9a6355db64e4c86335efb901c5dfbab1a5a8c56786d83865951735` |
| `tests/test_charts_compat.py` | 4,016 | `2c9671f8b14353f4255625a26e96d36202c92e20235495b351d0dc4993efebb7` |
| `tests/test_cohort_identity.py` | 19,606 | `9ec5e5d5ae2edda7937e4d63135e847031be2ce5efa1f8c53b5d7b856dc86777` |
| `tests/test_dashboard_tabs.py` | 16,975 | `d16f7b51626953931c7471844d008c6643b50cf820df4875261dca4f6259d4b2` |
| `tests/test_live_mode_contract.py` | 19,542 | `3785cd027fba845f7d811852d1dda7f8354917ee4af5a4c8ead69248a527e9f0` |
| `tests/test_market_bar_timing.py` | 7,400 | `f5a6ef0a38dcc0d638ef3737b1bfdc418c83c12c13970b8d19576902eafc1fb8` |
| `tests/test_sentinel_product.py` | 33,015 | `0db5d8ea20bb32ad2e9a189531a3f0360c48c9523ee4a3e7a2095720abf08daa` |

## Synthetic demonstration

| file | bytes | sha256 |
|---|---|---|
| `demo/make_synthetic.py` | 8,119 | `a283dd83f5f5fd30375daa3b58237ef593017b4e1f51f6526767bafe4bfaa5ef` |
| `demo/run_demo.py` | 11,758 | `cf2b56014cea36ed7dfff9fa4e11f7cd070c98f94ef7e69403e44958b9220374` |
| `demo/synthetic_campaign/BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` | 6,656 | `ffc744d1526a88275483180eb309ad2e0f14d5ee2f63d84e004be9bb437a0d05` |
| `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 Traders only (1D).csv` | 301 | `0db68e9b99cc15c58fe396bd70732649886fd900da3b9af8bc6b766d1e31df72` |
| `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` | 6,820 | `e1480ef06fac99ee3152bad907e9480c98c292c95d262eb6eee3f31c80a5bcce` |
| `demo/synthetic_campaign/M1_XAUUSD_synthetic.csv` | 90,039 | `e79dce3101e5585b80356db61e0b8325c285a7f3b8fbd6606f84d9a3a82a87ff` |
| `demo/synthetic_campaign/complete_history_campaign_35/Campaign 35 Data 09 Mar 2026 Traders only (1D).csv` | 241 | `7eb9b2ff2afc7709304120619c5dfc75a6584637b0707355c6ac2c6a103f1215` |
| `demo/synthetic_campaign/complete_history_campaign_35/Campaign 35 Data 09 Mar 2026 XAUUSD only (1D).csv` | 6,892 | `6e97dd9cb1b15635404509a2a8146547a1a20decfcc8720a4f4c3bf49bea38ea` |
| `demo/synthetic_campaign/complete_history_campaign_35/history/Campaign 33 Data 24 Feb 2026 Traders only (1D).csv` | 74 | `258634e09b02e9d6726bfd83485999627b2785823563a38d67373016c3171550` |
| `demo/synthetic_campaign/complete_history_campaign_35/history/Campaign 34 Data 03 Mar 2026 Traders only (1D).csv` | 48 | `9c05b4b286db9e3b78a7ec76b2415cd72bc2ba0a34ffdbffeae432f00cc79d57` |
| `demo/synthetic_campaign/history/Campaign 97 Data 23 Mar 2026 Traders only (1D).csv` | 82 | `bad4b4bc9839e8b8f2d7f3b48d2ceb67e5bce8960115355ca832ec928f174988` |
| `demo/synthetic_campaign/history/Campaign 98 Data 30 Mar 2026 Traders only (1D).csv` | 89 | `7247fe6e8148c507666a4849c897e390c165d45693f96e883e45d4ba0a276523` |

## Evidence

| file | bytes | sha256 |
|---|---|---|
| `evidence/DEMO_TRANSCRIPT.txt` | 8,327 | `21189ba01226ddbe492f398f4ac4d00f5d09f37dbc21efebbd9bfb81c59931fe` |
| `evidence/FRESH_ENV_PROOF.md` | 2,006 | `bd0a5a97aace5880b4a1207b9ae71687c374ddf87d730d6ea33dbcb1643e0596` |
| `evidence/TEST_RESULTS.md` | 8,694 | `02bbbf47688b890984952419a8b889f185e0dda2eeffcb2a3bed330c7fc326cc` |
| `evidence/VISUAL_VERIFICATION.md` | 4,900 | `48f619ac7ff1481a2669157abc6f88d2d83e4c030d19e83aaa77ce044aa91d58` |
| `evidence/canonical_baseline_9cb18ec.json` | 15,868 | `a8a2741aad055ef3b0ea3eddd9b37e8cf03a707d5ed9b1f3c65f9933bd849f1b` |
| `evidence/fresh_env_proof.py` | 11,561 | `10acbef3c11b71f1a8a75b3dc761f0ac1add5a1bc56fab0c1905c98e59980f79` |
| `evidence/make_canonical_baseline.py` | 3,882 | `a65979c4a2cc42370b386c5432ffa96c09f440acbe3ddcc0bf12c546993f3bde` |
| `evidence/make_manifest.py` | 5,717 | `3744a5a0bec5a4fd93d00fc3051e112e496db0eda05207fe1c6ed847b7a8fcae` |
| `evidence/make_visual_verification.py` | 11,936 | `ca627a4c8de3979076ce16533eb483523502b6eb9b19f641a1df7ebfd65a89ee` |

## Other shipped files

| file | bytes | sha256 |
|---|---|---|
| `packaging/build_package.py` | 23,963 | `750983a36600fad5229a58e394370871b1f5e25fe23a427be3bdba55653c7635` |
| `packaging/package_smoke_test.py` | 17,348 | `ec965d48a65105513c7c1bafd2479b498106a6100d8b0f1962ebf27b12776d5e` |
| `presentation/DEMO_SCRIPT.md` | 7,028 | `00fb7fdf6936614057e2485c0fb7367609745cd283960471624cd7177bf25c41` |
| `presentation/OWNER_CHEAT_SHEET.md` | 4,824 | `e4ca52f342f7f79e50966cb8d9183f6258c820561338d9a51be3211930a2e9f2` |
| `presentation/SUBMISSION_EMAIL_DRAFT.md` | 2,660 | `1eb5eafc85642bbe6df4b3239ffcf293f63c5eea5f45c7195fc5a0f29a7b60f9` |

---

## Verify this manifest

```bash
cd stage4/sentinel_product
python evidence/make_manifest.py     # regenerates; the diff should be empty
sha256sum sentinel_desk/engine.py    # spot-check any row
```

52 files listed, excluding `__pycache__` and this manifest.
