# Stage 4 artefact manifest (pre-holdout)

Generated 2026-09-09T20:20:20.855547+00:00 by `stage4/code/verify_manifest.py`.

**Campaigns 67-82 outcome seal: INTACT.** No sealed row was read to produce any file listed here.

Hashes are of the WORKING-TREE bytes as git stores them. `.gitattributes` normalises `*.csv` to LF on commit, so a CSV written with CRLF hashes differently before and after its first commit -- regenerate the manifest after committing, not before. (This bit us once on the trials log; the content was byte-identical modulo line endings.)

SHA-256 of every Stage 4 artefact at the moment the protocol was declared ready for lock. Run `python stage4/code/verify_manifest.py --check` immediately before opening the seal, and again afterwards: together with the model artifact's own internal hash it is what lets *the model we locked* and *the model that produced the holdout numbers* be shown to be the same object rather than asserted to be.

| file | bytes | sha256 |
|---|---|---|
| `stage4/README.md` | 7,910 | `f1fb2138acd7caeb810f77021bb6bfb056204bd6a468e649fcbb5b5ae0f8db6e` |
| `stage4/code/artifact.py` | 10,801 | `d3b48c817828a8af51b18da66d1765083daf1364e5e69849405cbdfa2f787277` |
| `stage4/code/features.py` | 10,882 | `8bf38e6ef6444ba01d10b6c8ae6d578e55f791aaddce31ad4cc2ba9241d3ac4d` |
| `stage4/code/historical.py` | 5,947 | `1b2feb051e07c1ee6e1be488197264ce248bcc1d74dd9d971fc0a571731c59fb` |
| `stage4/code/make_sealed_inventory.py` | 4,492 | `de144ef88a6aa0806a561c0c705b538f8398079b28b5f47a786e37a63d480a02` |
| `stage4/code/market.py` | 4,828 | `b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089` |
| `stage4/code/power.py` | 9,232 | `c6a13c5af94fcc973108f62111208156c6e3200e3fc0661c680ce233347cb658` |
| `stage4/code/run_calibration.py` | 11,294 | `2dcacaca3ac04f975fe9acbf6366fd23cc707e851e132831f65f290ec3f40bb9` |
| `stage4/code/run_development.py` | 11,334 | `9972506b20c1e4260ec7c8f376c75d703b4cec42c7007a48ece11a7a26ed158e` |
| `stage4/code/run_holdout.py` | 10,111 | `1cd5bf5c4ad74a7cce6032a132e423ced06e927ef72ba6963e94f46ff96dde4c` |
| `stage4/code/s4config.py` | 7,819 | `5e615c518444160b2d7bddee7ab2b8022e7aa4cef2ab8ea5b273eb4fe732fa58` |
| `stage4/code/s4loader.py` | 6,230 | `4c4fd223251adc8bf07d4e99b04e2d34c742ffc8428f167302b830f5fb44177d` |
| `stage4/code/seal.py` | 5,157 | `9b5f85e701b4925dbb37970ff639cc067a8ae732cd231c8d282430018e0eeff5` |
| `stage4/code/strategy.py` | 7,433 | `b1c6d0a42b56921bc5ecb72c3400016b6cf5ccb2a8a45e16da4ebf252d233a6d` |
| `stage4/code/tests/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `stage4/code/tests/conftest.py` | 328 | `9a16e83eaddcc030809762b47a8cd18548c3961996c291b78e8bdb170b688110` |
| `stage4/code/tests/synth.py` | 3,146 | `fef91bd6eba95b45fcab593c6da4e79a855d5850ac6ff0c7a4109884b8c6bf21` |
| `stage4/code/tests/test_decision_engine.py` | 7,618 | `c701bb21f1c741b2ad1db4cc6640c6dd21c028022c2d4187f04d956c8f5146fa` |
| `stage4/code/tests/test_determinism_and_verdict.py` | 9,487 | `43040f8dc25918eb1e43fe1f038886951973f707e9113ccde8787ae370c2d8b4` |
| `stage4/code/tests/test_leakage_guards.py` | 6,339 | `6be2b7e0f6fa5bb40b97bc491cb7d420d6750d017e8ee33144619c8773d6b694` |
| `stage4/code/tests/test_matches_stage3.py` | 3,578 | `2b59ae04741456bbe965da5dc7affdbcbc0912e4b22e5d3262bc3960ce169978` |
| `stage4/code/tests/test_seal_and_scope.py` | 6,417 | `51f42419d87acbaf745904015a146068881d4f81f3bb8ace3d62c32a418d7340` |
| `stage4/code/tests/test_two_clocks.py` | 6,135 | `ac513f612bb05c74a7213ea79c751eef442018592214d2dceedcbb95d21ac696` |
| `stage4/code/tests/test_v11_estimand_and_secondary.py` | 9,767 | `8a5496e30152747594b7bc1c8604bf555258ea8efc02b21edd28f83a8df6ef7e` |
| `stage4/code/tests/test_walkforward.py` | 5,846 | `78d719937c6d13f01088cb8272994c0d68eabf939375900e74249a23420dc984` |
| `stage4/code/validate.py` | 18,793 | `3fa09d2e3bc7a8d2c9c85f4ae6b2edd259f14d1307e31a492b8b2c85228cd981` |
| `stage4/code/verify_manifest.py` | 4,518 | `80f873b8c2213169c759df40949b5d692d6863456611326775c8fcc7f086b627` |
| `stage4/code/walkforward.py` | 7,796 | `79378e9d48117a4af5b14c9612816115aaa7a5343192a78e08bd54ae5c4167f7` |
| `stage4/evidence/Stage4_Calibration_Run_Metadata.json` | 542 | `cfc3645ae25903535df408f3bef50dc01d9641290875dd2f111afdf331a91147` |
| `stage4/evidence/Stage4_Concentration_Check.csv` | 2,122 | `3b20c85d5f11a2c5906919e30608132c39d6b9f2fb0b3d64e87aa138637c0746` |
| `stage4/evidence/Stage4_Concentration_Check.json` | 671 | `b8a8c04b6e98039e35e47702fbca5c2eaf8ec6cab8188f437e36af8969917656` |
| `stage4/evidence/Stage4_Development_Candidates.csv` | 1,096 | `111a48f8962b8e83fd0508dee2656c0d9921c83df30726707d818a271e5c6dd5` |
| `stage4/evidence/Stage4_Development_DoseResponse.csv` | 282 | `2b43ee40d636b70cb664ff0522db9bb712fe3b77c7952b814f45a1942f5596b0` |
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
| `stage4/evidence/Stage4_Sealed_Data_Inventory.md` | 6,563 | `d0ed448fcd64699c152a8396d732f2248fd86c44fa86bb66ba8c1d60166e68f6` |
| `stage4/evidence/Stage4_Secondary_Slope.json` | 435 | `a1b0a688683088dba7acf833f3b3a9cb95ffa806b961f142324a823dbf195288` |
| `stage4/evidence/Stage4_Threshold_Calibration.csv` | 1,123 | `6e17e57b2db4bb00c22d3c236f17dadcdcd7ba80e1f1a492d1dd00422eb31f88` |
| `stage4/evidence/runs/Stage4_Calibration_OUTPUT.txt` | 9,829 | `494d1fe88b5f9472408f0ecfd8af7da927c2bc00114a30e32323ea8195f4a563` |
| `stage4/evidence/runs/Stage4_Development_OUTPUT.txt` | 6,888 | `be99517240d928807d931ce3694f72c1d6fd3a4e4296e2699d1c94102e7be5e0` |
| `stage4/evidence/runs/Stage4_Engine_OUTPUT.txt` | 5,459 | `bc56c65d61e4ca54338a940916bde39821084b2c0d13b0dcd9a236eee6a0a64e` |
| `stage4/evidence/runs/Stage4_Holdout_SEAL_REFUSAL.txt` | 722 | `99f0aadfcfe3a079752e4ced7634b1e3ba9a8564c9c5ca3c8f5d2369df1c1c64` |
| `stage4/evidence/runs/Stage4_Prototype_OUTPUT.txt` | 4,779 | `fe0fd3d470d1299818862cab0c8747ad23c5de6b27477d0511c4b7e8ec876fdc` |
| `stage4/evidence/runs/Stage4_Test_Suite_OUTPUT.txt` | 18,820 | `953f798ca12c1ec60a6b1d50c83668b4188e7d5035ec3fe2f712b8c17f278ab1` |
| `stage4/model/stage4_model_artifact.json` | 7,886 | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` |
| `stage4/notebooks/C22_Stage4_Development_and_Preflight.ipynb` | 32,381 | `84aebd8cf89520ef3678447d26466c4b6fbc3315b7c4620161cf091f428c1d19` |
| `stage4/notebooks/C22_Stage4_Development_and_Preflight_EXECUTED.ipynb` | 84,734 | `4e07ff6e3175b6ea3bc149d7cf092c5b351974e5756d0d05c5e745a923954816` |
| `stage4/notebooks/build/build_notebook.py` | 26,032 | `3d932d1a9e80232b461cc3545505e54d86c05555836ea0609b8c22fd0ca865f1` |
| `stage4/prototype/breach_score.py` | 9,174 | `7d128fce58679ddb90e15b9147ce09b3e7ec0ea02e55ecd4e186d049c14ef56c` |
| `stage4/prototype/breach_score_constants.json` | 595 | `f9f0c5f38c5bd28a8e6644aef1f9b19356eb86e0aa6def01eb20d8c8d8949aa6` |
| `stage4/prototype/decision_engine.py` | 10,131 | `9c055c99536a53ae38e0bf169c60da04c9a84592954591fe9d16f0fb19592cf0` |
| `stage4/prototype/run_engine.py` | 7,838 | `bb4eeda0f096f8317bda6ccf338221e3bea5e1a2462a3c1ff54a44404ef06d0b` |
| `stage4/prototype/run_prototype.py` | 7,833 | `0bfa273bf8483112ce2bde96f1be7c0ef325d1723b297649221858da53e19389` |
| `stage4/python-version.txt` | 8 | `59cd171bfba8dfdcbe3343f94efd5294eb6c2298fe7afad8da1d54834089d7dc` |
| `stage4/report/C22_Stage4_Report_SCAFFOLD.md` | 11,483 | `6dc6ae0eac2d591fb806450509f45b8e5178ef95024888ff26ab7b33f9663d8c` |
| `stage4/requirements.txt` | 124 | `8d91dfe5624631607744f97d2e3b9b557a441ba3f5aaf4afd2206ca49a976f1d` |
| `stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md` | 4,735 | `3df2eccec02bd9a94f4b89fb420352e7fae31f08765c22e56b09cb7e766ab7a0` |
| `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md` | 27,885 | `cc62f0130d403c5593fb52ba884720f8fd6e0aa9ef346e4371d2564fa972a4ad` |
| `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.1.md` | 33,809 | `9a51ad403f4b830401b38c756d622702255f4172c1bc08e25aa30b93e96b9808` |
| `stage4/spec/C22_Stage4_RiskPrototype_EvaluationPlan_PREREGISTERED.md` | 4,416 | `3fd3ca38dd66f1de12621e894eec0f591a105b1a1bd0003a23e85e42bcd9d558` |
| `stage4/trials/C22_Stage4_Trials_Log.csv` | 39,984 | `7c02f1019e1f1564b69ab8452d9efa79857db5423113aabb7ba38bec8fb62625` |
| `stage4/trials/C22_Stage4_Trials_Log.md` | 12,609 | `2fa9485c9daff83fba558645e5c3770f392cb90902eb739f488cf1780ef1c17d` |

72 files.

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
