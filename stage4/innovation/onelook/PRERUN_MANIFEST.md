# Pre-run manifest — combined Campaign 67–82 one-look run

Generated 2026-09-14T08:05:35.316310+00:00.

**NOT RUN. Authorisation FALSE. Campaigns 67–82 not opened.**

Every hash below is verified by `onelook/preflight.py` before a sealed byte is read, and again after the run finishes.

## Identities that decide a number

| what | value |
|---|---|
| branch | `stage4-innovation-sprint` |
| package commit | `01b6b960c95310e54a79a573732eb181fb0b7ecd` |
| locked `main` commit | `0251f76658c8e8134e37b6e86afb0de63e83b0d6` |
| Sentinel model version | `sentinel-risk-model-1.0.0` |
| Sentinel product version | `sentinel-risk-product-1.1.0` |
| **model_sha256** | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` |
| **artifact_sha256** | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |
| hand-score baseline constants | `d1a2016e7f42514858d3e09c4b57b4e0db2c691abd73b37bdeb24a630ee523d3` |
| evaluation campaigns | 67–82 (16 campaigns) |
| required files | 16 User Trades + 16 User Data, one per campaign |
| bootstrap | B = 2000, seed 42 |

## Governing documents and frozen artefacts

| file | sha256 |
|---|---|
| `stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md` | `8863e4d2a9316a73f17c6cde5ced43c31e2b7733fb0110345cffa65a5ea3e9ed` |
| `stage4/innovation/C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md` | `42c7b50e26a1931fee7e738b1f362b621fed3d64dc36e20f4386937294fb35a0` |
| `stage4/innovation/sentinel/sentinel_model_v1_1.json` | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| `stage4/innovation/sentinel/sentinel_baseline_constants.json` | `7cd30120fd33f728f5411f1284da07928c5bddcd6962deeb28fecd1057b6dc80` |
| `stage4/model/stage4_model_artifact.json` | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` |

## The execution package

| file | bytes | sha256 |
|---|---:|---|
| `stage4/innovation/run_final_onelook.py` | 22,215 | `8543e6c7dc6f5b6b07b3c28cf05f78e8e40468e5c3cebde1e67a11f55c9631a6` |
| `stage4/innovation/onelook/preflight.py` | 15,327 | `932aa9e144b3b1c74d5b1083b53da80d0374eb12f81e2c06417b5d36f53d0ad6` |
| `stage4/innovation/onelook/sentinel_holdout.py` | 17,584 | `4a63313c9344f12614c4fef6d2c11b6c646ce7dec26f32022fda2ad047917738` |
| `stage4/innovation/onelook/pinned_hashes.json` | 1,560 | `44e13975b3a1b0a2e01dd72a07d0983baa045d90a6c3621b7ba1e8937f838478` |
| `stage4/innovation/onelook/COMBINED_EXECUTION_PLAN.md` | 7,190 | `fa60d9cde85c912cb9b9148ffc8e644a0eb0542559a8bb7f20c71f11da2f4f6c` |
| `stage4/innovation/onelook/EXECUTION_COMMAND.md` | 3,289 | `d559abb8c5d8d1a90fd2b87d781ae72a5d4139247039e19489741a7ba0c600e1` |
| `stage4/innovation/onelook/FAILURE_PROCEDURE.md` | 3,353 | `5c3f582654a15896cf3181993b541c8b463cbe0ab422662349198cd884758796` |
| `stage4/innovation/onelook/REHEARSAL_LOG.md` | 3,806 | `2824be44e7c1e146470ebadaae3341cfbf6ddc14dd40f416372b427f76a82331` |
| `stage4/innovation/onelook/templates/SENTINEL_RESULT_TEMPLATE.md` | 3,393 | `28d6bafe04f2f88a3cb52dac4205be37a3fe1931300de97f9c22a32eff1c52d3` |
| `stage4/innovation/onelook/templates/FADE_RESULT_TEMPLATE.md` | 1,473 | `ae1c5063d9c9236f6781f83cc43a328fa532346c3078ba823eff4b8350931575` |
| `stage4/innovation/onelook/templates/COMPLIANCE_RESULT_TEMPLATE.md` | 1,655 | `d5000c43563fcb3bcc80659b969e9c51057311deb4ccd67ca1564da1ae2751ab` |
| `stage4/innovation/tests/test_onelook_runner.py` | 19,805 | `11cf8b502be3de794ba467b08fe74f21d9c83a7dca8638797ee3d8ffb59fab23` |

## Pinned implementation files

Bytes that decide a number. A change to any of these refuses the run.

| file | sha256 |
|---|---|
| `stage4/code/features.py` | `8bf38e6ef6444ba01d10b6c8ae6d578e55f791aaddce31ad4cc2ba9241d3ac4d` |
| `stage4/code/run_holdout.py` | `1bd03591b8e67da803b997c0f44f8413ebc85d701d4f7b70e292e1bd5b89ce0b` |
| `stage4/code/s4loader.py` | `4c4fd223251adc8bf07d4e99b04e2d34c742ffc8428f167302b830f5fb44177d` |
| `stage4/code/seal.py` | `9b5f85e701b4925dbb37970ff639cc067a8ae732cd231c8d282430018e0eeff5` |
| `stage4/code/strategy.py` | `b1c6d0a42b56921bc5ecb72c3400016b6cf5ccb2a8a45e16da4ebf252d233a6d` |
| `stage4/code/validate.py` | `7a97ff55d00df8b0841c5938a0e98489029828d03cc87ac197c0345f9892b79a` |
| `stage4/code/walkforward.py` | `4586999b76403843c29c851f387007cdda4a5b25aadf1ad1cd2ac3905b3ea78f` |
| `stage4/innovation/compliance.py` | `797336c4b057bd405ec671cf14efb9cc13f5493361e80e130bac8f7a732d8c7e` |
| `stage4/innovation/identity.py` | `5117e165a84f23b9d362e5804f5a8a8ea867b344945b831918c71f783b1e6697` |
| `stage4/innovation/onelook/sentinel_holdout.py` | `4a63313c9344f12614c4fef6d2c11b6c646ce7dec26f32022fda2ad047917738` |
| `stage4/innovation/person_cluster.py` | `d05dc366521dab984bfd9afaaaca5a842ee71524d8adf0055804f6b6ac16216f` |
| `stage4/innovation/run_model_a.py` | `984fbefe81ae26423e6d4d2fa12a815cbfaafa5282e9a9d7bbc84a508c48916e` |
| `stage4/innovation/sentinel/sentinel.py` | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` |
| `stage4/innovation/sprint_features.py` | `909f2244e7251b51386c25d66eeebf5560829a629337e2920b4abd584cecb0fd` |
| `stage4/model/stage4_model_artifact.json` | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` |

## Seal state

| | |
|---|---|
| `STAGE4_HOLDOUT_AUTHORIZED` | `False` |
| authorisation phrase | `VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN` |
| environment variable | `C22_STAGE4_HOLDOUT_AUTHORIZED` |
| campaigns 67–82 | **not opened, read, inspected, hashed, copied or scored** |

Both gates are required; neither alone opens anything, and a test asserts it.
