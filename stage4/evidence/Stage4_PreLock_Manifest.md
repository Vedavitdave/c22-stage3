# Stage 4 artefact manifest (pre-holdout)

Generated 2026-09-09T03:50:33.501689+00:00 by `stage4/code/verify_manifest.py`.

**Campaigns 67-82 outcome seal: INTACT.** No sealed row was read to produce any file listed here.

SHA-256 of every Stage 4 artefact at the moment the protocol was declared ready for lock. Run `python stage4/code/verify_manifest.py --check` immediately before opening the seal, and again afterwards: together with the model artifact's own internal hash it is what lets *the model we locked* and *the model that produced the holdout numbers* be shown to be the same object rather than asserted to be.

| file | bytes | sha256 |
|---|---|---|
| `stage4/README.md` | 5,451 | `bcac9e2afc16158c810bc5e293573356e29f766752a9407c11c458c07f02db52` |
| `stage4/code/artifact.py` | 7,402 | `94c4a0f10483bead5868a7d6ea10695001faf1392e98451dbef62402f81cad06` |
| `stage4/code/features.py` | 10,882 | `8bf38e6ef6444ba01d10b6c8ae6d578e55f791aaddce31ad4cc2ba9241d3ac4d` |
| `stage4/code/make_sealed_inventory.py` | 4,492 | `de144ef88a6aa0806a561c0c705b538f8398079b28b5f47a786e37a63d480a02` |
| `stage4/code/market.py` | 4,828 | `b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089` |
| `stage4/code/power.py` | 8,165 | `dc8cbc50a9f68103adebf4bd80b209ae91e1b86f004a73a6c8b1b5d4255ecb44` |
| `stage4/code/run_calibration.py` | 9,958 | `005eea7e431b342f51b989a1d46e13934aed713c2495a1bafe496aa445294bc1` |
| `stage4/code/run_development.py` | 6,407 | `674aa36a7ab8457adf3a805aa90fee3186b39d45535176da33d17c919be07675` |
| `stage4/code/run_holdout.py` | 8,239 | `b590d18378b47df925c5c8f44e54345d74c464f48b399cbfee61bf89e60d4f30` |
| `stage4/code/s4config.py` | 5,371 | `f743faef7c988d7585823bd1ee7b6717491cc84a347d114ce6780d7cbbab661d` |
| `stage4/code/s4loader.py` | 6,230 | `4c4fd223251adc8bf07d4e99b04e2d34c742ffc8428f167302b830f5fb44177d` |
| `stage4/code/seal.py` | 5,157 | `9b5f85e701b4925dbb37970ff639cc067a8ae732cd231c8d282430018e0eeff5` |
| `stage4/code/strategy.py` | 7,433 | `b1c6d0a42b56921bc5ecb72c3400016b6cf5ccb2a8a45e16da4ebf252d233a6d` |
| `stage4/code/tests/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `stage4/code/tests/conftest.py` | 328 | `9a16e83eaddcc030809762b47a8cd18548c3961996c291b78e8bdb170b688110` |
| `stage4/code/tests/synth.py` | 3,146 | `fef91bd6eba95b45fcab593c6da4e79a855d5850ac6ff0c7a4109884b8c6bf21` |
| `stage4/code/tests/test_determinism_and_verdict.py` | 6,375 | `e0fd33ee43f29efc4cc9ebb707f10ce13cfae421831cf9b6f7bf0570e346cb2a` |
| `stage4/code/tests/test_leakage_guards.py` | 6,339 | `6be2b7e0f6fa5bb40b97bc491cb7d420d6750d017e8ee33144619c8773d6b694` |
| `stage4/code/tests/test_matches_stage3.py` | 3,578 | `2b59ae04741456bbe965da5dc7affdbcbc0912e4b22e5d3262bc3960ce169978` |
| `stage4/code/tests/test_seal_and_scope.py` | 6,417 | `51f42419d87acbaf745904015a146068881d4f81f3bb8ace3d62c32a418d7340` |
| `stage4/code/tests/test_two_clocks.py` | 6,135 | `ac513f612bb05c74a7213ea79c751eef442018592214d2dceedcbb95d21ac696` |
| `stage4/code/tests/test_walkforward.py` | 5,846 | `78d719937c6d13f01088cb8272994c0d68eabf939375900e74249a23420dc984` |
| `stage4/code/validate.py` | 12,233 | `6b219d40e740a8fff17e6c03efef455b3fb76450d2209be45ab347f3c57f6acb` |
| `stage4/code/verify_manifest.py` | 4,117 | `a52441745290701808dc2c5902dafc35b3a7868e37448cfe2e61de5e6ddf2708` |
| `stage4/code/walkforward.py` | 7,176 | `5b58e2031ae77e63afb61bb5f7376f2fa2aa5d0fc37a24be3676126299b2bf9d` |
| `stage4/evidence/Stage4_Calibration_Run_Metadata.json` | 542 | `1ea832704f9ab63a1b3765fc6b64327a8e248b8679593caf386c333771610c5f` |
| `stage4/evidence/Stage4_Development_Candidates.csv` | 964 | `424c19c3884bb213dee45abd467150f79e307827c6e794fef91a0c3e2fb0954d` |
| `stage4/evidence/Stage4_Development_DoseResponse.csv` | 282 | `2b43ee40d636b70cb664ff0522db9bb712fe3b77c7952b814f45a1942f5596b0` |
| `stage4/evidence/Stage4_Development_Readout.csv` | 1,161 | `88a2c820eeb1000109051f206c7a9cce3760854ad3efc78e339e6511b950e385` |
| `stage4/evidence/Stage4_Power_and_Coverage.csv` | 1,173 | `d7375d11aa16bbe47e9a4ccf66ed03d1aec0230bd57530d0cf24ade358921d9a` |
| `stage4/evidence/Stage4_Prototype_TierCounts_ByCampaign.csv` | 7,531 | `bb5e105059959dc1423e231d11cbfe6dc84065ba627818ec5432ddd2d106e078` |
| `stage4/evidence/Stage4_Prototype_TierOrder.csv` | 222 | `eeff5fdaf97465e03e38c5482643f21becb972ab99cc88c75693917a7166c28d` |
| `stage4/evidence/Stage4_Sealed_Data_Inventory.md` | 6,563 | `04d12e894794760691aa9d25b133766eb15f2b7c6aa7b48ae2e7ef3cfcc42ee5` |
| `stage4/evidence/Stage4_Threshold_Calibration.csv` | 1,116 | `efb50dfb520c83b6632314fa84b8b81558e9a5ae68886911cf126057aee8888d` |
| `stage4/evidence/runs/Stage4_Calibration_OUTPUT.txt` | 8,569 | `6baa16318cde46b9036f914437a5c287a2bf5aa593ee23ffc1edb561c421d3e4` |
| `stage4/evidence/runs/Stage4_Development_OUTPUT.txt` | 4,374 | `68f16ced9af52b6f08f0cda91c0850da42a1f97e0f7596d706d4196fd120dfd3` |
| `stage4/evidence/runs/Stage4_Holdout_SEAL_REFUSAL.txt` | 722 | `8296b8f9ae68b549f9683b250136af047b289b802a9830a6d3b996b94479ecb6` |
| `stage4/evidence/runs/Stage4_Prototype_OUTPUT.txt` | 4,779 | `d0fc11195a8dff56457ad2a1807aa6f4fe0a90d9758fd319162a65097bdd0762` |
| `stage4/evidence/runs/Stage4_Test_Suite_OUTPUT.txt` | 13,220 | `8b9eb388e13a82b3701f6839b37943cc568a5fadf975f4a369b149c8d3f69d77` |
| `stage4/model/stage4_model_artifact.json` | 6,454 | `c3f6c50f1d087a91a6b3b1be909e420757422474e8304ec488c816c0332ed4f8` |
| `stage4/notebooks/C22_Stage4_Development_and_Preflight.ipynb` | 24,370 | `55e065b285e11169debd881f706dd0a32c4762299ae8b7ff38529e6e1930b430` |
| `stage4/notebooks/C22_Stage4_Development_and_Preflight_EXECUTED.ipynb` | 68,320 | `4ca9c282a06b5c1d4c1de88a0e057be5dabf513d2329620fc0ab904b50965e05` |
| `stage4/notebooks/build/build_notebook.py` | 19,583 | `cdf4e51005d098c79bc7c7bfabea40c573b1b33c23b70a7f7f289c35fbed225e` |
| `stage4/prototype/breach_score.py` | 9,174 | `7d128fce58679ddb90e15b9147ce09b3e7ec0ea02e55ecd4e186d049c14ef56c` |
| `stage4/prototype/breach_score_constants.json` | 595 | `f9f0c5f38c5bd28a8e6644aef1f9b19356eb86e0aa6def01eb20d8c8d8949aa6` |
| `stage4/prototype/run_prototype.py` | 7,833 | `0bfa273bf8483112ce2bde96f1be7c0ef325d1723b297649221858da53e19389` |
| `stage4/python-version.txt` | 8 | `59cd171bfba8dfdcbe3343f94efd5294eb6c2298fe7afad8da1d54834089d7dc` |
| `stage4/report/C22_Stage4_Report_SCAFFOLD.md` | 6,563 | `d5eea7a8dca75703c6d5818aaffeeb5cdcb6811f7d8fd6e205439292b459ca75` |
| `stage4/requirements.txt` | 124 | `8d91dfe5624631607744f97d2e3b9b557a441ba3f5aaf4afd2206ca49a976f1d` |
| `stage4/spec/C22_Stage4_Protocol_READY_FOR_LOCK_v1.0.md` | 27,885 | `cc62f0130d403c5593fb52ba884720f8fd6e0aa9ef346e4371d2564fa972a4ad` |
| `stage4/trials/C22_Stage4_Trials_Log.csv` | 27,821 | `a2b468e3f0f5c6c70a7eaf8d5b258e560738a64798de071cd2c16ec81230814d` |
| `stage4/trials/C22_Stage4_Trials_Log.md` | 8,096 | `9ad71f21b81af8902ecbdcb684ba5a53c12caab61e624f340bfa123f69fdc21b` |

52 files.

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
