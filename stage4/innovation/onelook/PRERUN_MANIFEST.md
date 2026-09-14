# Pre-run manifest — combined Campaign 67–82 one-look run

Generated 2026-09-14T10:04:06.207282+00:00.

**NOT RUN. `STAGE4_HOLDOUT_AUTHORIZED` is `False` in source. No Campaign 67–82 outcome has been viewed, computed, retained or used.**

Every hash below is verified by `onelook/preflight.py` before a sealed byte is read, and again after the run finishes by the same function.

## Provenance — three commits, none of them self-referential

| role | commit | what it fixes |
|---|---|---|
| base / model | `01b6b960c95310e54a79a573732eb181fb0b7ecd` | Sentinel model 1.0.0, product 1.1.0, the identity correction and the corrected-input rerun. Historical. |
| implementation freeze | `4b74a6759e2232c7908daa385f46cfdd88910b1d` | the exact bytes of the code that will run. `preflight.check_implementation_freeze` proves no pinned file changed between this commit and `HEAD`. |
| authorised | **not printed here** | this manifest is part of that commit, so naming it here would be circular. It is supplied at run time in `C22_AUTHORIZED_ONELOOK_COMMIT` and must equal `HEAD` **and** `origin/stage4-innovation-sprint`. |

## Identities that decide a number

| what | value |
|---|---|
| branch | `stage4-innovation-sprint` |
| locked `main` commit | `0251f76658c8e8134e37b6e86afb0de63e83b0d6` |
| Sentinel model version | `sentinel-risk-model-1.0.0` |
| Sentinel product version | `sentinel-risk-product-1.1.0` |
| **model_sha256** | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` |
| **artifact_sha256** | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |
| hand-score baseline constants | `7bc6dc35798813273bfe650992b4b6d8768fa0320cff7f0c814ea3d9009a82c3` |
| baseline constants version | `sentinel-baseline-handscore-1.1.0` |
| frozen Platt slope | `0.013962149984658934` |
| frozen Platt intercept | `-0.8018080042911784` |
| evaluation campaigns | 67–82 (16 campaigns) |
| required files | 16 User Trades + 16 User Data, one per campaign |
| bootstrap | B = 2000, seed 42 |

## Governing documents and frozen artefacts

| file | sha256 |
|---|---|
| `stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md` | `8863e4d2a9316a73f17c6cde5ced43c31e2b7733fb0110345cffa65a5ea3e9ed` |
| `stage4/innovation/C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md` | `42c7b50e26a1931fee7e738b1f362b621fed3d64dc36e20f4386937294fb35a0` |
| `stage4/innovation/sentinel/sentinel_model_v1_1.json` | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| `stage4/innovation/sentinel/sentinel_baseline_constants.json` | `029842ba890000836c8cd37c4c1d7cca131a578cfb45258f4c5585a5ad3b9d24` |
| `stage4/model/stage4_model_artifact.json` | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` |

## The execution package

| file | bytes | sha256 |
|---|---:|---|
| `stage4/innovation/run_final_onelook.py` | 32,652 | `291f1e1466323c978e992e4fd6f9b78d60314e18d58f0a177c9da914afbc3f6c` |
| `stage4/innovation/onelook/preflight.py` | 32,879 | `f97c925222876e936d96fb69444ce23366fe13cf5098848a3bb574c7c6bf64cc` |
| `stage4/innovation/onelook/staged_identity.py` | 9,296 | `982cb4542de6f33d05ca6e1d338176c242830c987bfed4be71ca05f645478f20` |
| `stage4/innovation/onelook/sentinel_holdout.py` | 19,327 | `7d06aa5047961d4b43db27cd39811d9e1b6b5501408c22222058a540a18ef93d` |
| `stage4/innovation/onelook/pinned_hashes.json` | 1,902 | `fca01787323541c3467501801c28a69f93e3d429b904e52eb925324df4cf746f` |
| `stage4/innovation/onelook/COMBINED_EXECUTION_PLAN.md` | 9,329 | `43bf9fb0dacc550d7111d048a9096617cb4b1ae2067a5c551357037398b2ecb7` |
| `stage4/innovation/onelook/EXECUTION_COMMAND.md` | 6,445 | `3afda852c65bcadddc896cf8808d6f3442eb305311eca7657aac31408b4a59d4` |
| `stage4/innovation/onelook/FAILURE_PROCEDURE.md` | 4,223 | `975ebd365207a11ab8dca3a58073f76832cb9c199c9852d47261788a9c1e1ebf` |
| `stage4/innovation/onelook/REHEARSAL_LOG.md` | 7,143 | `dd60e4de436e3407c4fdd964b24ac83d5b0b77a19d803ec56121441d77007c45` |
| `stage4/innovation/onelook/templates/SENTINEL_RESULT_TEMPLATE.md` | 3,393 | `28d6bafe04f2f88a3cb52dac4205be37a3fe1931300de97f9c22a32eff1c52d3` |
| `stage4/innovation/onelook/templates/FADE_RESULT_TEMPLATE.md` | 1,473 | `ae1c5063d9c9236f6781f83cc43a328fa532346c3078ba823eff4b8350931575` |
| `stage4/innovation/onelook/templates/COMPLIANCE_RESULT_TEMPLATE.md` | 1,655 | `d5000c43563fcb3bcc80659b969e9c51057311deb4ccd67ca1564da1ae2751ab` |
| `stage4/innovation/tests/test_onelook_runner.py` | 51,181 | `ad79036e5eea11d3fc50549eddb3a358af2bf84d70947a874ffed5ee3bead4fa` |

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
| `stage4/innovation/onelook/preflight.py` | `f97c925222876e936d96fb69444ce23366fe13cf5098848a3bb574c7c6bf64cc` |
| `stage4/innovation/onelook/sentinel_holdout.py` | `7d06aa5047961d4b43db27cd39811d9e1b6b5501408c22222058a540a18ef93d` |
| `stage4/innovation/onelook/staged_identity.py` | `982cb4542de6f33d05ca6e1d338176c242830c987bfed4be71ca05f645478f20` |
| `stage4/innovation/person_cluster.py` | `d05dc366521dab984bfd9afaaaca5a842ee71524d8adf0055804f6b6ac16216f` |
| `stage4/innovation/run_final_onelook.py` | `291f1e1466323c978e992e4fd6f9b78d60314e18d58f0a177c9da914afbc3f6c` |
| `stage4/innovation/run_model_a.py` | `984fbefe81ae26423e6d4d2fa12a815cbfaafa5282e9a9d7bbc84a508c48916e` |
| `stage4/innovation/sentinel/sentinel.py` | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` |
| `stage4/innovation/sprint_features.py` | `909f2244e7251b51386c25d66eeebf5560829a629337e2920b4abd584cecb0fd` |
| `stage4/model/stage4_model_artifact.json` | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` |

## Seal state

| | |
|---|---|
| `STAGE4_HOLDOUT_AUTHORIZED` in source | `False` |
| authorisation phrase | `VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN` |
| environment variable | `C22_STAGE4_HOLDOUT_AUTHORIZED` |
| authorised-commit variable | `C22_AUTHORIZED_ONELOOK_COMMIT` |
| Campaign 67–82 **analytical outcome seal** | **INTACT** |

Three gates are required and none alone opens anything: the source flag, the authorisation phrase, and the authorised commit. A test asserts each.

### What the seal claim does and does not say

No Campaign 67–82 outcome, effect, relationship or model result has been viewed, computed, retained or used in any design decision.

It would not be accurate to say no byte of those campaigns has ever been read, and this manifest does not say it. Two events are on the record and are preserved rather than tidied away:

1. **A disclosed containment incident (9 Sep 2026).** Running the frozen Stage 3 suite with `C22_TRADES_DIR` pointed at the shared folder loaded Campaign 67–82 rows into memory, because the Stage 3 loader has no cutoff by default. No value was printed, aggregated, reported or used; no outcome, coverage, effect, label, correlation or subgroup was computed; nothing was persisted; no design decision was informed by it. Remedied by a development-only view, a path-level seal and a regression test.
2. **An authorised metadata count (11 Sep 2026).** With Vedavit's explicit authorisation and on C22's confirmation that the data was uploaded, `accountId` **and nothing else** was read from Campaigns 67–82 to obtain aggregate row and account counts; campaign came from the filename, identifiers were hashed on read and none was retained. All 24 other columns were refused.

The seal that matters for the validity of the one-look test is the **analytical** one, and it is intact: nothing about how those campaigns behave has been seen, so nothing in this package could have been tuned to them.
