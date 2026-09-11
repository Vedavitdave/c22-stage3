# Stage 4 artefact manifest (pre-holdout)

Generated 2026-09-11T08:58:14.945146+00:00 by `stage4/code/verify_manifest.py`.

**Campaigns 67-82 outcome seal: INTACT.** No Campaign 67-82 OUTCOME, summary, effect or statistic was read, retained or used to produce any file listed here. One authorised metadata count WAS performed on those files -- the `accountId` column only, campaign taken from the filename, under C22's explicit authorisation of 10 September 2026 -- and its aggregate results are in `Stage4_Sealed_Metadata_Counts.md`. Saying no sealed row was ever read would be inaccurate; saying no sealed outcome was read is accurate.

Hashes are of the WORKING-TREE bytes as git stores them. `.gitattributes` normalises `*.csv` to LF on commit, so a CSV written with CRLF hashes differently before and after its first commit -- regenerate the manifest after committing, not before. (This bit us once on the trials log; the content was byte-identical modulo line endings.)

SHA-256 of every Stage 4 artefact at the moment the protocol was declared ready for lock. Run `python stage4/code/verify_manifest.py --check` immediately before opening the seal, and again afterwards: together with the model artifact's own internal hash it is what lets *the model we locked* and *the model that produced the holdout numbers* be shown to be the same object rather than asserted to be.

| file | bytes | sha256 |
|---|---|---|
| `stage4/README.md` | 9,200 | `9fade5e5eebe6385672db7774e884715251087fe52d02988526e8f269ae6d4fb` |
| `stage4/code/artifact.py` | 10,801 | `d3b48c817828a8af51b18da66d1765083daf1364e5e69849405cbdfa2f787277` |
| `stage4/code/count_sealed_metadata.py` | 9,225 | `26b5d9845313d67fe76e3bdf8ccb5cb0c9090af142631146f8bad7a006eb6210` |
| `stage4/code/features.py` | 10,882 | `8bf38e6ef6444ba01d10b6c8ae6d578e55f791aaddce31ad4cc2ba9241d3ac4d` |
| `stage4/code/historical.py` | 5,947 | `1b2feb051e07c1ee6e1be488197264ce248bcc1d74dd9d971fc0a571731c59fb` |
| `stage4/code/make_canonical_figures.py` | 12,152 | `6c1e16740daeee30c368bad343bb436c015a9b5c90a6d88d50484248cc85f023` |
| `stage4/code/make_sealed_inventory.py` | 4,492 | `de144ef88a6aa0806a561c0c705b538f8398079b28b5f47a786e37a63d480a02` |
| `stage4/code/market.py` | 4,828 | `b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089` |
| `stage4/code/power.py` | 13,818 | `e8b8645f2e988af79edd8e9291c352c1dc7814887ac56372f8f1f1875c77043f` |
| `stage4/code/prelock_verification.py` | 11,444 | `c151bf993fe4bd1a183a7e37447545cfbe774dcf0a0d4b805bbb0aa6cea9eafb` |
| `stage4/code/run_calibration.py` | 11,294 | `2dcacaca3ac04f975fe9acbf6366fd23cc707e851e132831f65f290ec3f40bb9` |
| `stage4/code/run_development.py` | 11,334 | `9972506b20c1e4260ec7c8f376c75d703b4cec42c7007a48ece11a7a26ed158e` |
| `stage4/code/run_holdout.py` | 17,697 | `1bd03591b8e67da803b997c0f44f8413ebc85d701d4f7b70e292e1bd5b89ce0b` |
| `stage4/code/s4config.py` | 7,819 | `5e615c518444160b2d7bddee7ab2b8022e7aa4cef2ab8ea5b273eb4fe732fa58` |
| `stage4/code/s4loader.py` | 6,230 | `4c4fd223251adc8bf07d4e99b04e2d34c742ffc8428f167302b830f5fb44177d` |
| `stage4/code/seal.py` | 5,157 | `9b5f85e701b4925dbb37970ff639cc067a8ae732cd231c8d282430018e0eeff5` |
| `stage4/code/strategy.py` | 7,433 | `b1c6d0a42b56921bc5ecb72c3400016b6cf5ccb2a8a45e16da4ebf252d233a6d` |
| `stage4/code/tests/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `stage4/code/tests/conftest.py` | 328 | `9a16e83eaddcc030809762b47a8cd18548c3961996c291b78e8bdb170b688110` |
| `stage4/code/tests/synth.py` | 3,146 | `fef91bd6eba95b45fcab593c6da4e79a855d5850ac6ff0c7a4109884b8c6bf21` |
| `stage4/code/tests/test_decision_engine.py` | 7,618 | `c701bb21f1c741b2ad1db4cc6640c6dd21c028022c2d4187f04d956c8f5146fa` |
| `stage4/code/tests/test_determinism_and_verdict.py` | 11,155 | `ce2362374bd612e023feed00cbb7cb70cdccb3ac0f0b6b1f277368d3243e72d7` |
| `stage4/code/tests/test_leakage_guards.py` | 6,339 | `6be2b7e0f6fa5bb40b97bc491cb7d420d6750d017e8ee33144619c8773d6b694` |
| `stage4/code/tests/test_locked_run_compliance.py` | 9,537 | `a8e1192ee8c26abd3d8186257f322b5f072deddab705e2d16763e851d7fa526b` |
| `stage4/code/tests/test_matches_stage3.py` | 3,578 | `2b59ae04741456bbe965da5dc7affdbcbc0912e4b22e5d3262bc3960ce169978` |
| `stage4/code/tests/test_metadata_counter.py` | 6,206 | `3fca10e0ff492fe964507fc1c385980c6df412eaed2139a736951b2b0d640958` |
| `stage4/code/tests/test_seal_and_scope.py` | 6,417 | `51f42419d87acbaf745904015a146068881d4f81f3bb8ace3d62c32a418d7340` |
| `stage4/code/tests/test_two_clocks.py` | 6,135 | `ac513f612bb05c74a7213ea79c751eef442018592214d2dceedcbb95d21ac696` |
| `stage4/code/tests/test_v11_estimand_and_secondary.py` | 9,767 | `8a5496e30152747594b7bc1c8604bf555258ea8efc02b21edd28f83a8df6ef7e` |
| `stage4/code/tests/test_walkforward.py` | 5,846 | `78d719937c6d13f01088cb8272994c0d68eabf939375900e74249a23420dc984` |
| `stage4/code/validate.py` | 21,791 | `7a97ff55d00df8b0841c5938a0e98489029828d03cc87ac197c0345f9892b79a` |
| `stage4/code/verify_manifest.py` | 4,994 | `9187218598f5f4119fa258b2f49753eba168fe36993531ec6aea95fa6ded23d7` |
| `stage4/code/walkforward.py` | 8,538 | `4586999b76403843c29c851f387007cdda4a5b25aadf1ad1cd2ac3905b3ea78f` |
| `stage4/evidence/SUPERSEDED_v1.0_Stage4_Development_DoseResponse.csv` | 282 | `2b43ee40d636b70cb664ff0522db9bb712fe3b77c7952b814f45a1942f5596b0` |
| `stage4/evidence/Stage4_Calibration_Run_Metadata.json` | 729 | `59628c1eae11634cbd2f2ddf3d64efb8d686afc3fbb84f53711ba19e0f833152` |
| `stage4/evidence/Stage4_Canonical_Figures.md` | 6,167 | `6125176978cd4345d026af8a810a3245d11e11ee887c8eee9d8eef772a1a16d0` |
| `stage4/evidence/Stage4_Concentration_Check.csv` | 2,122 | `3b20c85d5f11a2c5906919e30608132c39d6b9f2fb0b3d64e87aa138637c0746` |
| `stage4/evidence/Stage4_Concentration_Check.json` | 671 | `b8a8c04b6e98039e35e47702fbca5c2eaf8ec6cab8188f437e36af8969917656` |
| `stage4/evidence/Stage4_Development_Candidates.csv` | 1,096 | `111a48f8962b8e83fd0508dee2656c0d9921c83df30726707d818a271e5c6dd5` |
| `stage4/evidence/Stage4_Development_Readout.csv` | 1,200 | `4b32c71e03f854db9c9ce9ca84e0e25db4ffaf004c5e42b9aabe54321fa76694` |
| `stage4/evidence/Stage4_Engine_Action_Summary.csv` | 712 | `8b03172ab13364065352946e40062b5e0b07781da4cf5df3aa58498ae479fcb0` |
| `stage4/evidence/Stage4_Engine_Decisions_ByCampaign.csv` | 12,646 | `a1fd234ec7df89449b8777eaf293d279a8c7de1d6489040c18b04ea3994ae12e` |
| `stage4/evidence/Stage4_Engine_Risk_Evaluation.csv` | 307 | `e1c9ea21a91ad0124866bd7add6e88a48c031e09a59999bf15a5fec9c515646d` |
| `stage4/evidence/Stage4_Engine_Risk_Evaluation.json` | 507 | `361962377647d97c67c0ac0c8a74c3f4718489fb73c6801ede691355a292ee58` |
| `stage4/evidence/Stage4_Escalation_Tiers.csv` | 430 | `0a8d579982993e3bc783c56224fc881359ba3951ad872044214944501a059225` |
| `stage4/evidence/Stage4_Historical_PerCampaign.csv` | 1,913 | `35e97ae1a0cdeee7ddacd4733ae8c1cdb7cae9d2495c399347eb0cd0c2da7707` |
| `stage4/evidence/Stage4_Historical_Thresholds.csv` | 260 | `dc3a8b34e868e577bd6e03453bd54f7d7981f40dd495bc5ea78a6ca20a505487` |
| `stage4/evidence/Stage4_Historical_WalkForward.json` | 1,220 | `173ce87cbaac31ca33489bc09529c38296e82e167dcb2100d3bbb67446969a9d` |
| `stage4/evidence/Stage4_Power_and_Coverage.csv` | 1,703 | `0eca7d0a22d5f52a7366ef8fe659f91f1e85443443d56b5e2798dcc2f486f1af` |
| `stage4/evidence/Stage4_Prototype_TierCounts_ByCampaign.csv` | 7,531 | `bb5e105059959dc1423e231d11cbfe6dc84065ba627818ec5432ddd2d106e078` |
| `stage4/evidence/Stage4_Prototype_TierOrder.csv` | 222 | `eeff5fdaf97465e03e38c5482643f21becb972ab99cc88c75693917a7166c28d` |
| `stage4/evidence/Stage4_Sealed_Counts.json` | 4,794 | `9d2bf2daa148e4a75b7344ac9bb3536e37ba0e1ea656803f03cb6af09925c677` |
| `stage4/evidence/Stage4_Sealed_Data_Inventory.md` | 6,563 | `d0ed448fcd64699c152a8396d732f2248fd86c44fa86bb66ba8c1d60166e68f6` |
| `stage4/evidence/Stage4_Sealed_Metadata_Counts.md` | 2,207 | `85e5cb9e6c91d0a15535298fce7e6c093187dbf0d7911449502143467ad0f9a5` |
| `stage4/evidence/Stage4_Secondary_Slope.json` | 435 | `a1b0a688683088dba7acf833f3b3a9cb95ffa806b961f142324a823dbf195288` |
| `stage4/evidence/Stage4_Threshold_Calibration.csv` | 1,123 | `6e17e57b2db4bb00c22d3c236f17dadcdcd7ba80e1f1a492d1dd00422eb31f88` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_Engine_ByCampaign.csv` | 6,024 | `1ef2c42c5139405316d18fc89eec2fc75d179c1f6a4184288f68bdef331cd868` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_Escalation_Tiers.csv` | 429 | `16b4b6f87c28682f8acaa8fdab0a32ff56219875ac211b6d9e0410896c987bef` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_PerCampaign.csv` | 959 | `0e9370e347281c75c3dbf53bb377b5f88403857fdc53cf7e9bba0186ffbf6bf0` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_Result.json` | 3,489 | `63ea8a736be8acff5d39d47c39c091b90360a6d79cfbb317379d35475385c10d` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_Risk_ActionSummary.csv` | 710 | `24ebbf2959c131afd3226645a8df6f8bf3333e149b62946b1594055d3b74e830` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_Risk_Evaluation.json` | 729 | `f0b2f4d1788b36e577493a72abd75c3cc8ab7f84796ea754897a087e28691a4f` |
| `stage4/evidence/rehearsal/Rehearsal_Stage4_Holdout_Risk_TierDistribution.csv` | 305 | `b7275a01409651aaea549a27f5170cee01ecf922e6d8d24169c750cb2be08e48` |
| `stage4/evidence/runs/Stage4_Calibration_OUTPUT.txt` | 9,829 | `494d1fe88b5f9472408f0ecfd8af7da927c2bc00114a30e32323ea8195f4a563` |
| `stage4/evidence/runs/Stage4_Development_OUTPUT.txt` | 6,888 | `be99517240d928807d931ce3694f72c1d6fd3a4e4296e2699d1c94102e7be5e0` |
| `stage4/evidence/runs/Stage4_Engine_OUTPUT.txt` | 5,459 | `bc56c65d61e4ca54338a940916bde39821084b2c0d13b0dcd9a236eee6a0a64e` |
| `stage4/evidence/runs/Stage4_Holdout_SEAL_REFUSAL.txt` | 722 | `5fb404b43c0a7de2987942b32d02cf9b56a75fc57477735fdbcb1cbaaeb98d5b` |
| `stage4/evidence/runs/Stage4_PreLock_Verification_v1.3.txt` | 3,828 | `fd9f5ca9dba038d975443db4cad2163586315cc567f4b4bef28a91e723c8a54c` |
| `stage4/evidence/runs/Stage4_Prototype_OUTPUT.txt` | 4,779 | `fe0fd3d470d1299818862cab0c8747ad23c5de6b27477d0511c4b7e8ec876fdc` |
| `stage4/evidence/runs/Stage4_Rehearsal_OUTPUT_v1.3.txt` | 9,626 | `467dbb9a10eaa207659008d2c864ecd7f1ba5023d3b61c1abbfe0a486bfa3e87` |
| `stage4/evidence/runs/Stage4_Sealed_Metadata_OUTPUT.txt` | 1,490 | `3cd938ced965c95d2585386388888023e082f71cf5d8ca1821682c6b3217bf3b` |
| `stage4/evidence/runs/Stage4_Test_Suite_OUTPUT.txt` | 21,744 | `9abb9b737b4c958c6eab1b10831999b226c92fa3ed9a9021442d66f2930b2e9d` |
| `stage4/model/stage4_model_artifact.json` | 7,886 | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` |
| `stage4/notebooks/C22_Stage4_Development_and_Preflight.ipynb` | 33,310 | `65eb20124b859b7882298da3f9a5615a7012683154f0b897a07f0cfcbc5dc3ee` |
| `stage4/notebooks/C22_Stage4_Development_and_Preflight_EXECUTED.ipynb` | 85,663 | `4f8d41d7c5d0c93f0c712e228653e681f001aed4baaff36417b8dc74ef5b35a7` |
| `stage4/notebooks/build/build_notebook.py` | 26,835 | `48737f5787893bbe3d420e0b03ed71ff8b38255bfd6f1ef62691653b60e4600e` |
| `stage4/prototype/breach_score.py` | 9,174 | `7d128fce58679ddb90e15b9147ce09b3e7ec0ea02e55ecd4e186d049c14ef56c` |
| `stage4/prototype/breach_score_constants.json` | 595 | `f9f0c5f38c5bd28a8e6644aef1f9b19356eb86e0aa6def01eb20d8c8d8949aa6` |
| `stage4/prototype/decision_engine.py` | 10,131 | `9c055c99536a53ae38e0bf169c60da04c9a84592954591fe9d16f0fb19592cf0` |
| `stage4/prototype/run_engine.py` | 7,838 | `bb4eeda0f096f8317bda6ccf338221e3bea5e1a2462a3c1ff54a44404ef06d0b` |
| `stage4/prototype/run_prototype.py` | 7,833 | `0bfa273bf8483112ce2bde96f1be7c0ef325d1723b297649221858da53e19389` |
| `stage4/python-version.txt` | 8 | `59cd171bfba8dfdcbe3343f94efd5294eb6c2298fe7afad8da1d54834089d7dc` |
| `stage4/report/C22_Stage4_Report_SCAFFOLD.md` | 12,142 | `da4a32adacdea97268a59eb22a0ded7c7cf8a8e9432a258b0ba346a5232c75e2` |
| `stage4/requirements.txt` | 124 | `8d91dfe5624631607744f97d2e3b9b557a441ba3f5aaf4afd2206ca49a976f1d` |
| `stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md` | 4,735 | `3df2eccec02bd9a94f4b89fb420352e7fae31f08765c22e56b09cb7e766ab7a0` |
| `stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md` | 44,034 | `8863e4d2a9316a73f17c6cde5ced43c31e2b7733fb0110345cffa65a5ea3e9ed` |
| `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md` | 27,885 | `cc62f0130d403c5593fb52ba884720f8fd6e0aa9ef346e4371d2564fa972a4ad` |
| `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.1.md` | 33,809 | `9a51ad403f4b830401b38c756d622702255f4172c1bc08e25aa30b93e96b9808` |
| `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.2.md` | 39,322 | `f87c1b8939bee1c4a7c0200c447e5ac2e09127aa7247841c9eb48b721204b527` |
| `stage4/spec/C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md` | 4,416 | `3fd3ca38dd66f1de12621e894eec0f591a105b1a1bd0003a23e85e42bcd9d558` |
| `stage4/trials/C22_Stage4_Trials_Log.csv` | 50,730 | `a671968bd879e4421d5c5de810d6d154b7118c384ae9efb3b299f8c9c96ea8db` |
| `stage4/trials/C22_Stage4_Trials_Log.md` | 22,341 | `bf96f215cd2dcb4f7f0dca0351426b41760ccf064e495f463b91cb9142b125cb` |

92 files.

## Frozen Stage 3 artefacts referenced but NOT modified

| file | sha256 |
|---|---|
| `code/model.py` | `a8828acc3ca611865e698c295ab970979e26191dee27b08e4a0355e234141512` |
| `code/loader.py` | `03d2f290e903cc9420e236226fe8d903a8b66438e668a8b234b98fdd87391334` |
| `code/config.py` | `3da381bdd93bbb7fa08194a87b4edd0bd5f639ab012576d90fa15c8fd27708cb` |
| `spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md` | `00d49b27ba6107cef08b6162687daaefcf781fd4866c07112e07f3c421b5e303` |
| `model/model_artifact.json` | `0eefbf2c66e9c0f6b91961c656c59c97959be5217865d878215368f1030b90bb` |
| `results/Stage3_Validation_Results.md` | `97c897b5106afb599a2f7d91f4e4f4ac6fea4fa930b1d78d26de3296317918af` |
| `trials/C22_Stage3_Trials_Log.csv` | `e9c69684e7702251570e80e2361c93cb7c6a733ba77c7a43da252b4d3cf476e1` |
