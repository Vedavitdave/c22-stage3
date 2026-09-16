# Submission manifest — C22 Sentinel

Generated 2026-09-16 03:51:00 UTC by `evidence/make_manifest.py`. Every shipped file with its SHA-256. This manifest necessarily excludes itself.

* product release — `1.1.1`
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
| `sentinel_desk/__init__.py` | 532 | `f700b4e118559c46efa3abfeac8fdf55b73edbc4922236c27e22824bf0db6975` |
| `sentinel_desk/engine.py` | 67,155 | `12dfd08b8cc229e2da713dff766546ca3bfadb3fc891665255a94bbebc964d6d` |

## Interfaces

| file | bytes | sha256 |
|---|---|---|
| `dashboard.py` | 38,629 | `8e42e84f375ad52d3140c1ebe44deac930f6ebf4310a53a0ee9e996c2f6a4a77` |
| `score_campaign.py` | 4,856 | `bc863f81ecf23e21b557d07c2866ed477f27758b90b47e916a4486a66f00486b` |
| `run_dashboard.sh` | 326 | `4ec6863faa0a67ebf89e01a1b4ace27ad4be0b98d764b339c814cc892504195f` |
| `requirements.txt` | 208 | `7346e61bcebc3be65407c6c9f12b799b5b425a1dbd8d6c1b899292b5efa8d3c2` |
| `README.md` | 6,255 | `d44e8fb7b125fabef8de32c571daa6d6012154c9dd65b7d3b1c1c260eaf59e91` |

## Documentation

| file | bytes | sha256 |
|---|---|---|
| `docs/ARCHITECTURE.md` | 9,292 | `08cace09f1417d1860126931c8146dd5f214492ea8abea0b425f0a6693006ead` |
| `docs/BUSINESS_USER_GUIDE.md` | 8,625 | `61999942bacf85ac5103fe862716a70e32ddd124a920efd191a570f31bd13eb1` |
| `docs/C22_Sentinel_Shadow_Pilot.md` | 7,976 | `c7d2bf84779bc74c1c8b72d30130126777900b5bd6d461f17f634cd36480215c` |
| `docs/CHANGELOG.md` | 8,718 | `4b982b510cac2f587e6e4492221caf2066c75a710b8209d23b3c4008ae0e115a` |
| `docs/INPUT_DATA_CONTRACT.md` | 7,631 | `3ab55558a90c6351b139638d7af6e17336ad2d8b10e45790977fab86c3b17ea3` |
| `docs/LIMITATIONS_AND_RESPONSIBLE_USE.md` | 7,476 | `508e6a73704838cba2089ba420b4e91b8b3d0fcbe45e3dbc3cd1fea4bb926fe2` |
| `docs/MODEL_CARD.md` | 8,671 | `c57e846d5df4e0f9d4065488be9de391d5baaa52b07699afa0f9ea6c39be453f` |
| `docs/OUTPUT_DATA_DICTIONARY.md` | 11,421 | `9a7aec354fca16f239233bbf937156bf539b94a914c1458c05751140e5868358` |
| `docs/TECHNICAL_INTEGRATION_GUIDE.md` | 8,475 | `85938fa8809957ac14855645103c09aa8b515c080c24982652fb0f589566763f` |

## Tests

| file | bytes | sha256 |
|---|---|---|
| `tests/conftest_synth.py` | 5,089 | `d7583d431c1b705db41b9bd00cabf1eeb9cfe2fe93e87b79d441ebbdd422160d` |
| `tests/test_cohort_identity.py` | 12,608 | `dd57bf5ea355680053b367186b672af25409e5aaf6626bed91c57134d6ce7673` |
| `tests/test_dashboard_tabs.py` | 15,945 | `cf9fde3e36b747c6ae6995ca0f01c8ab7a2a37340e575a31bb4c2ab5b0e6ad4c` |
| `tests/test_live_mode_contract.py` | 15,458 | `f901f25eadfca0852899ecfd487522ae8327839c219b157d6cae5c5020694ddc` |
| `tests/test_sentinel_product.py` | 28,827 | `be082d005d3f6af50c3de3d42b2594adee19be498d45f57ed7c098fb48a829aa` |

## Synthetic demonstration

| file | bytes | sha256 |
|---|---|---|
| `demo/make_synthetic.py` | 6,563 | `99a0cfb00c1cc1b820b45b296b1062e5751f575340cd0aedf5fe685bbb3bfaf7` |
| `demo/run_demo.py` | 10,059 | `6c4cc3a488b37a707558093dabb3eec2874fae7b59b6a86efe2ebea73cfe3640` |
| `demo/synthetic_campaign/BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` | 6,656 | `ffc744d1526a88275483180eb309ad2e0f14d5ee2f63d84e004be9bb437a0d05` |
| `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 Traders only (1D).csv` | 301 | `0db68e9b99cc15c58fe396bd70732649886fd900da3b9af8bc6b766d1e31df72` |
| `demo/synthetic_campaign/Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv` | 6,820 | `e1480ef06fac99ee3152bad907e9480c98c292c95d262eb6eee3f31c80a5bcce` |
| `demo/synthetic_campaign/M1_XAUUSD_synthetic.csv` | 90,039 | `e79dce3101e5585b80356db61e0b8325c285a7f3b8fbd6606f84d9a3a82a87ff` |
| `demo/synthetic_campaign/history/Campaign 97 Data 23 Mar 2026 Traders only (1D).csv` | 82 | `bad4b4bc9839e8b8f2d7f3b48d2ceb67e5bce8960115355ca832ec928f174988` |
| `demo/synthetic_campaign/history/Campaign 98 Data 30 Mar 2026 Traders only (1D).csv` | 89 | `7247fe6e8148c507666a4849c897e390c165d45693f96e883e45d4ba0a276523` |

## Evidence

| file | bytes | sha256 |
|---|---|---|
| `evidence/DEMO_TRANSCRIPT.txt` | 7,586 | `bf97a882cf743d54612a48fd4c9cf33a37ff56c79ee23eac6d9cedb979ba0924` |
| `evidence/TEST_RESULTS.md` | 6,276 | `616b76a9489584cc1cf67a8d4682c31e40e408869d16bd6e456caa6fbe22a1a5` |
| `evidence/VISUAL_VERIFICATION.md` | 4,027 | `caac7a0e52913a2f5424ec85f917688df4f2d9ea24a2a4ad9bad09f546afe51c` |
| `evidence/make_manifest.py` | 5,620 | `b5d8553724e660a33339ebcf91b94ec4254dac9eac280949737ec5fe0f8ce3aa` |
| `evidence/make_visual_verification.py` | 9,386 | `57544ce2a6775eb564fa68f06474b8e671da3f92e15cb44417d5a1256a603b45` |

---

## Verify this manifest

```bash
cd stage4/sentinel_product
python evidence/make_manifest.py     # regenerates; the diff should be empty
sha256sum sentinel_desk/engine.py    # spot-check any row
```

34 files listed, excluding `__pycache__` and this manifest.
