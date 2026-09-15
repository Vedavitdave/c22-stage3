# Stage 4 identity-correction manifest

Generated 2026-09-15T06:11:36.146256+00:00 by `stage4/innovation/make_manifest.py`.

**Campaigns 67–82 outcome seal: INTACT.** Nothing listed here was produced from, or informed by, any campaign 67–82 trade, User Data row, market row or filename beyond the refusal count in the User Data audit. `STAGE4_HOLDOUT_AUTHORIZED` is `False`.

Hashes are of the WORKING-TREE bytes as git stores them; `.gitattributes` normalises `*.csv` to LF on commit, so regenerate this manifest **after** committing, not before.

## Locked artefacts — must be byte-identical to `0251f76`

| file | sha256 | matches the lock |
|---|---|:--:|
| `stage4/spec/C22_Stage4_Protocol_LOCKED_v1.3.md` | `8863e4d2a9316a73f17c6cde5ced43c31e2b7733fb0110345cffa65a5ea3e9ed` | yes |
| `stage4/code/run_holdout.py` | `1bd03591b8e67da803b997c0f44f8413ebc85d701d4f7b70e292e1bd5b89ce0b` | yes |
| `stage4/code/seal.py` | `9b5f85e701b4925dbb37970ff639cc067a8ae732cd231c8d282430018e0eeff5` | yes |
| `stage4/code/validate.py` | `7a97ff55d00df8b0841c5938a0e98489029828d03cc87ac197c0345f9892b79a` | yes |
| `stage4/code/walkforward.py` | `4586999b76403843c29c851f387007cdda4a5b25aadf1ad1cd2ac3905b3ea78f` | yes |
| `stage4/code/strategy.py` | `b1c6d0a42b56921bc5ecb72c3400016b6cf5ccb2a8a45e16da4ebf252d233a6d` | yes |
| `stage4/code/features.py` | `8bf38e6ef6444ba01d10b6c8ae6d578e55f791aaddce31ad4cc2ba9241d3ac4d` | yes |
| `stage4/code/s4config.py` | `5e615c518444160b2d7bddee7ab2b8022e7aa4cef2ab8ea5b273eb4fe732fa58` | yes |
| `stage4/code/s4loader.py` | `4c4fd223251adc8bf07d4e99b04e2d34c742ffc8428f167302b830f5fb44177d` | yes |
| `stage4/code/power.py` | `e8b8645f2e988af79edd8e9291c352c1dc7814887ac56372f8f1f1875c77043f` | yes |
| `stage4/code/historical.py` | `1b2feb051e07c1ee6e1be488197264ce248bcc1d74dd9d971fc0a571731c59fb` | yes |
| `stage4/model/stage4_model_artifact.json` | `e4aaed43c0dc9d74031cc4226f67c6dc688a6aa79b7df859cdc787800343c8df` | yes |
| `stage4/prototype/breach_score.py` | `7d128fce58679ddb90e15b9147ce09b3e7ec0ea02e55ecd4e186d049c14ef56c` | yes |
| `stage4/prototype/breach_score_constants.json` | `f9f0c5f38c5bd28a8e6644aef1f9b19356eb86e0aa6def01eb20d8c8d8949aa6` | yes |
| `stage4/prototype/decision_engine.py` | `9c055c99536a53ae38e0bf169c60da04c9a84592954591fe9d16f0fb19592cf0` | yes |
| `code/model.py` | `a8828acc3ca611865e698c295ab970979e26191dee27b08e4a0355e234141512` | yes |
| `code/loader.py` | `03d2f290e903cc9420e236226fe8d903a8b66438e668a8b234b98fdd87391334` | yes |
| `code/config.py` | `3da381bdd93bbb7fa08194a87b4edd0bd5f639ab012576d90fa15c8fd27708cb` | yes |
| `spec/C22_Stage3_Validation_Spec_LOCKED_v1.9.md` | `00d49b27ba6107cef08b6162687daaefcf781fd4866c07112e07f3c421b5e303` | yes |
| `model/model_artifact.json` | `0eefbf2c66e9c0f6b91961c656c59c97959be5217865d878215368f1030b90bb` | yes |

**All 20 locked artefacts unchanged: yes.**

## Frozen model and product hashes

| artefact | model_version | product_version | model_sha256 | artifact_sha256 |
|---|---|---|---|---|
| `stage4/innovation/sentinel/sentinel_model_v1.json` | sentinel-risk-model-1.0.0 | sentinel-risk-1.0.0 | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` | `c30eabd53d619fc1330bfcc910e9e68e5b6babd954fcb3117f4a09f0baa5f4f9` |
| `stage4/innovation/sentinel/sentinel_model_v1_1.json` | sentinel-risk-model-1.0.0 | sentinel-risk-product-1.1.0 | `07682fe5f1562d053c675334be09924584defd967b7c28c2652ab73623986564` | `23bd28b23736dbb1502aff97c777d6339c21a1725e67b96734b43e0f08c58566` |

**The MODEL is unchanged across product versions: yes** -- the model hash is computed identically over both artefacts and covers only target, coefficients, preprocessing, feature set and order, bands and cohort constants. v1.0.0's single `artifact_sha256` mixed model content with product metadata and is not comparable.

## Identity-correction artefacts

| file | bytes | sha256 |
|---|---:|---|
| `stage4/innovation/C22_Stage4_Account_Identity_Code_Use_Map.md` | 8,485 | `91c4fd8510479359a185714e3f6b10ca5f9dbcc1d8f27509e6ec07570b32c3c4` |
| `stage4/innovation/C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED.md` | 9,484 | `19471931eb799ac61d500b799e9b97f128bb9d03c4f55f67ed19b3908166c6b6` |
| `stage4/innovation/C22_Stage4_Holdout_Evaluation_Protocol_PREREGISTERED_v2.md` | 9,079 | `42c7b50e26a1931fee7e738b1f362b621fed3d64dc36e20f4386937294fb35a0` |
| `stage4/innovation/C22_Stage4_Identity_Before_After_Report.md` | 6,905 | `55574e0bbe8995470144dd71263617020cd57582242be77e64a647ed0573c733` |
| `stage4/innovation/C22_Stage4_Identity_Before_After_Report_v3.md` | 8,207 | `f90e2273ee02c71566083d6b6779fd1fda618d1169a16c26a76e2740029db0c7` |
| `stage4/innovation/C22_Stage4_Identity_Correction_Decision_Memo.md` | 8,466 | `39b76772f89acd823fbf70ff2ba525d12629b64b4e39bc6e2089ce8ae421b080` |
| `stage4/innovation/C22_Stage4_Identity_Correction_Decision_Memo_v3.md` | 6,977 | `296f02f31020d1c0bdf0604be318f5216a841c8c43eb5f16d25c3556693fa647` |
| `stage4/innovation/C22_Stage4_Identity_and_Join_Audit.md` | 7,177 | `6162effb04d7caa507d4516ee45fa2ac69a1e02af7ba9d05befbc6c7a206a32f` |
| `stage4/innovation/C22_Stage4_Identity_and_Join_Audit_v3.md` | 6,908 | `60d5ac4d3c8ac08cbc4bebd3d08bc86e549ddf6c1af28cf200a147e8c9504de0` |
| `stage4/innovation/C22_Stage4_Innovation_Business_Recommendation.md` | 6,059 | `4ac69082008a9e0554b233257e2283704ae3708d4252660294475cab0965a8cc` |
| `stage4/innovation/C22_Stage4_Innovation_Leakage_and_Test_Report.md` | 7,653 | `9b6373f94b7af8b5fd8d9d6a7571fe7b8219c28b40e6f7ae100adf87dd68a928` |
| `stage4/innovation/C22_Stage4_Innovation_Model_Comparison.md` | 4,720 | `76b04787df8fbf821ffd9884086b4a5f0d496e3dbc26648b8183f1da6da626b8` |
| `stage4/innovation/C22_Stage4_Innovation_Sprint_Decision.md` | 9,187 | `d635e9a88659f17b62e5e82bb0f4129e09200ab837b9ee11450b15bc408eefae` |
| `stage4/innovation/C22_Stage4_Innovation_Sprint_Plan_LOCKED.md` | 16,515 | `f02a8907689807ea521f07ae47d5ceb6efacf102070ab042ba40a12fc1a11eb8` |
| `stage4/innovation/C22_Stage4_Innovation_Trials_Log.csv` | 36,313 | `a245f49cb72674f9855c36d76524e08eab966e3982a21a6575b60d3238164e40` |
| `stage4/innovation/C22_Stage4_Personalised_Sentinel_Protocol_AMENDMENT_v2.md` | 6,142 | `2761542113f4d136b9a1754a5f6c739e5c0a7a7a6240760d6b27313968a809bf` |
| `stage4/innovation/C22_Stage4_Personalised_Sentinel_Protocol_LOCKED.md` | 8,172 | `133f394ab6e6535e2f9581723a7f83ad3f5ba48d15a0eb22677e6d56ff800944` |
| `stage4/innovation/C22_Stage4_UserData_Admissibility_Audit.md` | 7,620 | `7c90d5ed6bcf12fad40afe778e8d71f26d023428baeb7b966a1ad9567a4c9ead` |
| `stage4/innovation/README.md` | 7,100 | `5a9aad11df5dc3ccfc56afa6ef1f94eb8beffe8ce55dbbc01c5e1f18f4fc9360` |
| `stage4/innovation/append_identity_trials.py` | 8,428 | `70c594694cac48d3edaf239de3df418de56f9ddf994f19670f7ce6aabe4f384b` |
| `stage4/innovation/append_v3_trials.py` | 10,589 | `32fe2921f8d27fe44a3728b94dfd69cdf260b5d0fc39a13240266348a8ca9811` |
| `stage4/innovation/audit_userdata.py` | 7,800 | `c7a3e49e897671d928ffcc2fedc7990f4d29c03c60dece4697b4869ebdc6774e` |
| `stage4/innovation/compliance.py` | 6,266 | `797336c4b057bd405ec671cf14efb9cc13f5493361e80e130bac8f7a732d8c7e` |
| `stage4/innovation/evidence/Compliance_MultipleAccounts_PerCampaign_v3.csv` | 427 | `a0601c45e7e0672ca22879745a789f6ca96fcac7cea9f4f9817b804ebe3b9cba` |
| `stage4/innovation/evidence/Identity_Audit_CampaignsPerPerson.csv` | 98 | `305a11aee22ba6172b4dd00bb97d200ea7201696fb942af9836844c5db50ad3d` |
| `stage4/innovation/evidence/Identity_Audit_CampaignsPerPerson_v3.csv` | 152 | `46d71ef699d058203c2bf90b69ca4a25cf2a9ba0b22537201cbf7251ba33fd9e` |
| `stage4/innovation/evidence/Identity_Audit_Facts.json` | 1,297 | `66dbb1a1b10b24c7181204593d0a409017a54abbd5da5c1cd177372f1931b411` |
| `stage4/innovation/evidence/Identity_Audit_Facts_v3.json` | 2,848 | `3493eece57774f35f8c6f6c6de98c6730f846ec6e1f4512830231bd2dd011a57` |
| `stage4/innovation/evidence/Identity_Audit_PerCampaign.csv` | 1,653 | `009a83c50061d197d756f4c962a8163863292d6286bfa08276abb01f366f2a10` |
| `stage4/innovation/evidence/Identity_Audit_PerCampaign_v3.csv` | 1,744 | `503c27d3a74f32a78a99a2574ce3ccf1e71e4e8ae046f471022f8c15a68e5c58` |
| `stage4/innovation/evidence/Identity_Code_Use_Map.csv` | 35,744 | `b6e877cd809e4aa4952e563cf3ef15601b72506abeea4a1ceedcb0aa314fa60e` |
| `stage4/innovation/evidence/ModelA_Calibration.json` | 3,717 | `11e70c720545263733cb397104587c00f91ab451b633e09f58c1325913388e28` |
| `stage4/innovation/evidence/ModelA_Results.json` | 4,189 | `bb99cd7166b98e1700e667166f14cd10740c0ccac1df9d8c4117149645a985ee` |
| `stage4/innovation/evidence/ModelA_SPR-A1_coefficients_by_campaign.csv` | 11,205 | `e3753fa842b651500f176f82a5bc542274529b5a0b67daa7ceea26a5111e089f` |
| `stage4/innovation/evidence/ModelA_SPR-A1_permutation_importance_by_campaign.csv` | 11,749 | `b85055239faf32f7a5246190907c3d18ffefb24eeef3242f1b9f04eb60a203b3` |
| `stage4/innovation/evidence/ModelA_SPR-A2_coefficients_by_campaign.csv` | 11,258 | `44d00eef54182fc062d9a013e9a9e6d5612c710ac69c0eb107683d737938091b` |
| `stage4/innovation/evidence/ModelA_SPR-A2_permutation_importance_by_campaign.csv` | 11,787 | `a502eab0d6e2c4fcd26fd7d1983dec7785ff5bc3ce20e9c2b40a402aa81005ea` |
| `stage4/innovation/evidence/ModelA_SPR-A3_coefficients_by_campaign.csv` | 9,940 | `391bd51bc0db046946a013a47178cdaaafc7102d9be2def241afd5a8d688bc86` |
| `stage4/innovation/evidence/ModelA_SPR-A3_permutation_importance_by_campaign.csv` | 10,376 | `9327f9f36bd0c3d5df9307ce387a95b1e96fecca309ef7aa4a70e3a5e2efd080` |
| `stage4/innovation/evidence/ModelA_SPR-A4_coefficients_by_campaign.csv` | 13,510 | `ed70ae9b035cacd2df827fbfc79169686bea9d44c60e8198c69cc2c34a57092c` |
| `stage4/innovation/evidence/ModelA_SPR-A4_permutation_importance_by_campaign.csv` | 14,197 | `319317dd8426ca16bc58c9c2a3fe1662af17b6f3a4c668494a7db9c7eab098f0` |
| `stage4/innovation/evidence/ModelB_Archetype_Profiles_K4.csv` | 815 | `30d9f1892df7f6251beebb465dc99c196bf7de6f827b538d391d8d729fddb634` |
| `stage4/innovation/evidence/ModelB_Results.json` | 3,810 | `dc4efa07e0a8710c8efcf6fa08f91e07fa4cc8947c0190b1aaff6b52205ad864` |
| `stage4/innovation/evidence/ModelC_Results.json` | 4,274 | `7cf7ae71d73200a8a877215949621550aa3f341a7ee788edd7c2ebfe1358fd86` |
| `stage4/innovation/evidence/ModelP_Results.json` | 4,532 | `4960c1939d7b01b5ff21177b2439f1d3504ca709eaa1b9af70bcd193b5403f2c` |
| `stage4/innovation/evidence/ModelP_Results_v3.json` | 6,132 | `3702c83c3c5c3512e1191e9be32c011c4105d427d2744bf5d2d4bcf8df59b8e8` |
| `stage4/innovation/evidence/ModelP_SPR-P1_coefficients_by_campaign.csv` | 13,960 | `5fa22a3bf552a1dcfa918bfba30e9f24ef943b023b80f8ba5d060447b34c11d4` |
| `stage4/innovation/evidence/ModelP_SPR-P1_coefficients_by_campaign_v3.csv` | 14,116 | `7b2bdda474910a3e13aac232a3105239f80912eea6d810089c3d6fedcce389b1` |
| `stage4/innovation/evidence/ModelP_SPR-P2_coefficients_by_campaign.csv` | 12,196 | `51ad44bbcf3d4566a3780d14c214ddc34d5418f8712718abdff12467c02b3bb6` |
| `stage4/innovation/evidence/ModelP_SPR-P2_coefficients_by_campaign_v3.csv` | 12,037 | `83ad261273be7d52fee1f64f60664ae73849e7941ee501562d904f589726f0b4` |
| `stage4/innovation/evidence/ModelP_SPR-P3_coefficients_by_campaign.csv` | 12,248 | `b4cdc99b5fb56589b94d314586335d309a2053a4d01c1681d4e0fb86d9617b70` |
| `stage4/innovation/evidence/ModelP_SPR-P3_coefficients_by_campaign_v3.csv` | 12,220 | `cc695e58f7aff5693f5b5419609438daba6e6c2c96c5074632010bdc1b8117e9` |
| `stage4/innovation/evidence/ModelP_SPR-P4_coefficients_by_campaign.csv` | 13,960 | `5fa22a3bf552a1dcfa918bfba30e9f24ef943b023b80f8ba5d060447b34c11d4` |
| `stage4/innovation/evidence/ModelP_SPR-P4_coefficients_by_campaign_v3.csv` | 14,116 | `7b2bdda474910a3e13aac232a3105239f80912eea6d810089c3d6fedcce389b1` |
| `stage4/innovation/evidence/Revalidation_v2_Results.json` | 8,557 | `af6826805b43ad007eb724c0f9977d3db243b1f22e892815e6ab5e249f30ac4b` |
| `stage4/innovation/evidence/Revalidation_v2b_Results.json` | 12,549 | `0246351b1f2e7c0925b66fb368c765c5fdb15bc39d406153b0f1f9e62ee03edb` |
| `stage4/innovation/evidence/Revalidation_v3_Results.json` | 9,294 | `f597238b8c0a31406ccc267cb06c08f11553266d7725df30c23d91e483a9bffd` |
| `stage4/innovation/evidence/Revalidation_v3b_Results.json` | 12,560 | `0a6a46d83bffa6e9d1d9addde48b0aa291598929757ebd287d9d2f2bbc560a39` |
| `stage4/innovation/evidence/Sentinel_Band_Summary.csv` | 280 | `3d8b59be74b8408cd67cc6859e792d6dba932e2503e275ec59db67edaaf85abd` |
| `stage4/innovation/evidence/Sentinel_Band_Summary_v1_1.csv` | 280 | `3d8b59be74b8408cd67cc6859e792d6dba932e2503e275ec59db67edaaf85abd` |
| `stage4/innovation/evidence/Sentinel_Reason_Code_Frequency.csv` | 272 | `ad50bb6bc1e1a3c7f3286887a0a3e88f4434a36f9a0e66bf710e4399cebb89ab` |
| `stage4/innovation/evidence/Sentinel_Reason_Code_Frequency_v1_1.csv` | 272 | `ad50bb6bc1e1a3c7f3286887a0a3e88f4434a36f9a0e66bf710e4399cebb89ab` |
| `stage4/innovation/evidence/Sentinel_Run_Summary.json` | 716 | `647e7bd86388c3f037897b653173e04be40ec596384930d437c9ca388016ca95` |
| `stage4/innovation/evidence/Sentinel_Run_Summary_v1_1.json` | 1,123 | `eecc96209178d2c99cd8d4aa9cf11d3b7cb23563ecd8d34ab86272ba1bd8b022` |
| `stage4/innovation/evidence/Sentinel_Sample_Rows.csv` | 9,486 | `328d5f4b2fb4cfcfabe088387ee918139c6beb551265fc7e303f014956208e8e` |
| `stage4/innovation/evidence/Sentinel_Sample_Rows_v1_1.csv` | 9,835 | `bd1b30febd0d571ac05362ce686899098d45c3c3d7c7aa64832f4e3854d133b9` |
| `stage4/innovation/evidence/Sprint_Test_Output.txt` | 1,414 | `ea1e6d16d362b30a29d0883816020c7bc318d0c73e5e519a045c669f2f41dd71` |
| `stage4/innovation/evidence/UserData_Audit_Facts.json` | 5,563 | `67d918af33ae1f669e81336a82de074bf3ad3499835ec12dbb0e4f42012bcf63` |
| `stage4/innovation/evidence/V2_Calibration.json` | 2,348 | `b87d537479a36e15c18dd379eae1716145208ff4641b754437f26f0d5fb568bc` |
| `stage4/innovation/evidence/V2_Calibration_v3.json` | 2,348 | `b87d537479a36e15c18dd379eae1716145208ff4641b754437f26f0d5fb568bc` |
| `stage4/innovation/evidence/V2_PerCampaign_Fade_Evidence.csv` | 1,808 | `b0a9a1d07f2225e0e015951745b6b2e3aa768ce00dd169164318c35dc74b4778` |
| `stage4/innovation/evidence/V2_PerCampaign_Fade_Evidence_v3.csv` | 1,808 | `b0a9a1d07f2225e0e015951745b6b2e3aa768ce00dd169164318c35dc74b4778` |
| `stage4/innovation/evidence/V2_PerCampaign_Risk_Evidence.csv` | 3,212 | `69ee8b94fa2adda2be9f3b49869702b10d054df82f84f497b57b8aeddb3e26b0` |
| `stage4/innovation/evidence/V2_PerCampaign_Risk_Evidence_v3.csv` | 3,220 | `0410e0b6e94c56736d33a94149eaa85f721410a345116b1eac57ba1d549fa16b` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P1_delta.csv` | 379 | `4e67b32eb731ecf1d77ca7d2136d059bc1f7e64224564fb5a4bc6dd911e2cc3f` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P1_delta_v3.csv` | 715 | `355232899962a9f88527190f210a1a0753d71e8e646e2ffcf6711b698c2aff26` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P2_delta.csv` | 378 | `16ce2c5fde4c6a1ff79a6bd9e689725b86bc113de7f3c0aadcf86da2581578c0` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P2_delta_v3.csv` | 716 | `635d5a4ba4c269f97e216d5d78580a48b9feb4d8abe6d9ae2597b6e6f3233cef` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P3_delta.csv` | 390 | `635c08677d6be32696ec9102919001c336d9223498d6e749fe3257fd37ded65c` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P3_delta_v3.csv` | 731 | `6d9ab43d7414941c8bdcfb90b854d26ebfdab99e8a191c0844e85bd4a0fd7aad` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P4_delta.csv` | 379 | `e17c2f41b0def18c391d56aaa4dfecf72ce0368fb77806a7976c5d1b58951f93` |
| `stage4/innovation/evidence/V2_PerCampaign_SPR-P4_delta_v3.csv` | 716 | `35db838950696720777a9fdb11bfd97a3ab167b14e98b96affcf6d666acc8285` |
| `stage4/innovation/evidence/V2_RiskBand_Calibration.csv` | 343 | `bcaf6284e426b18b87a90de3cd78c5845c9681be3f802a9dc4b11e6b88f56446` |
| `stage4/innovation/evidence/V2_RiskBand_Calibration_v3.csv` | 343 | `bcaf6284e426b18b87a90de3cd78c5845c9681be3f802a9dc4b11e6b88f56446` |
| `stage4/innovation/figures/ModelA_Calibration.png` | 72,238 | `67f473089021802f39ef85554deff2c1eaa0fbce488ecc13b3505d245807ed1f` |
| `stage4/innovation/figures/ModelA_Campaign_Stability.png` | 148,389 | `35ca7676293c07872172818f3a4ccde20a4b4705b119289a008fa1236d07fa8d` |
| `stage4/innovation/figures/ModelA_Permutation_Importance.png` | 71,562 | `6773547e140526cc37f659175bef7765d57cdb67e06ca8e779ea380e20e534a7` |
| `stage4/innovation/figures/ModelB_Archetype_Profiles.png` | 105,914 | `a404fa2f65ded6cfdbf9cb4ed4cea14d1be1cc5b2982d70315f5320d8392f329` |
| `stage4/innovation/figures/ModelC_Concentration.png` | 87,089 | `03c3648d118e69c3bc137bb2102829bbe96c14c32b2bad9ae05be5e473a8fad2` |
| `stage4/innovation/figures/ModelC_Per_Campaign.png` | 50,546 | `71ccf51db0fbb572528353118488ac2ddf1bc27fb609a8c8bd94d766a910ae88` |
| `stage4/innovation/freeze_baseline_constants.py` | 6,250 | `4f3f6d52c35e7ab6e7dfbf963d4c1849dc6a69594f14256d3b12f9ef146a77fb` |
| `stage4/innovation/freeze_sentinel_model.py` | 13,053 | `8bd2633b17ce300eb3b31077571223694998fca2a2b62fdbf5dea89aec9394bd` |
| `stage4/innovation/identity.py` | 29,354 | `452298e0ba6bb0017d11e5178f502ba22d8957b1e737d94c0372dad1157dde68` |
| `stage4/innovation/make_before_after_report.py` | 12,760 | `fc4642181c13b3747376b86095e7f3f388a56a724a7d53b6b96fb76cd53765ba` |
| `stage4/innovation/make_charts.py` | 10,167 | `feb1af194af9d721bcede17d1c77bbe4e84237aa8b9279bf5ebc8c9cbc0bcc37` |
| `stage4/innovation/make_comparison_table.py` | 6,788 | `3cde9db899556f6c2480c88a77a53c1b18a3dfe581cad61287e63491e9210946` |
| `stage4/innovation/make_identity_use_map.py` | 8,233 | `972f7a5f9916f5c3b0dc3807eacf86a5dc72bb0d9deb4cef86ccca7a9c4b6cb1` |
| `stage4/innovation/make_manifest.py` | 7,002 | `d1d1acbae92780075ab888c75a753e88de85be8c73279f8f6302d0bcddfc98f2` |
| `stage4/innovation/make_notebook.py` | 11,787 | `92e45b34b4312b1a31746702be7a874daaf36d871b43257a23115cc8203a270c` |
| `stage4/innovation/notebooks/C22_Stage4_Innovation_Sprint.ipynb` | 15,071 | `a635a02da483aa66c06509fc39318da58bf7b18a99a1cfd532c809d20d0dc0b6` |
| `stage4/innovation/notebooks/C22_Stage4_Innovation_Sprint_EXECUTED.ipynb` | 52,222 | `6d7b11d3204c269639bfd1f2ba00f7a34554770afc38be558e3cd8f90e8f0060` |
| `stage4/innovation/onelook/COMBINED_EXECUTION_PLAN.md` | 9,329 | `43bf9fb0dacc550d7111d048a9096617cb4b1ae2067a5c551357037398b2ecb7` |
| `stage4/innovation/onelook/EXECUTION_COMMAND.md` | 6,445 | `3afda852c65bcadddc896cf8808d6f3442eb305311eca7657aac31408b4a59d4` |
| `stage4/innovation/onelook/FAILURE_PROCEDURE.md` | 4,223 | `975ebd365207a11ab8dca3a58073f76832cb9c199c9852d47261788a9c1e1ebf` |
| `stage4/innovation/onelook/PRERUN_MANIFEST.md` | 8,561 | `521e379c8f9cdc9de27d60a61bd0df3df2fcc7ebd843a6d8a3f616635581e434` |
| `stage4/innovation/onelook/REHEARSAL_LOG.md` | 7,143 | `dd60e4de436e3407c4fdd964b24ac83d5b0b77a19d803ec56121441d77007c45` |
| `stage4/innovation/onelook/attempt_1_SCHEMA_FAILURE_NOT_A_RESULT/ONELOOK_FAILURE.txt` | 1,613 | `900ad38ae6c517c7996dbf610217720302bc550214b7d6967cc32a3053924de1` |
| `stage4/innovation/onelook/attempt_1_SCHEMA_FAILURE_NOT_A_RESULT/README.md` | 3,990 | `67be0d12088cc6b380cc1aff77e20180557c822656bf040722d42f549800d46d` |
| `stage4/innovation/onelook/freeze_ref.json` | 758 | `9a708bc121b68a8a98720fb85bcbbf5a8e96a22f354fd3ffc878e9c5c3a1c175` |
| `stage4/innovation/onelook/make_prerun_manifest.py` | 12,490 | `63ff8f0729c16f36da1c617cd073fd1d14a90c63c75517852109cb3840272054` |
| `stage4/innovation/onelook/pinned_hashes.json` | 1,902 | `d141887b2fdb4ea4f8cadfc234de7250ca9a51991af66ce68f122913163922af` |
| `stage4/innovation/onelook/preflight.py` | 34,678 | `ccbad9e4ac9093220800725685fb9277f5dcc90f17a1167585e4b60f18e00fd1` |
| `stage4/innovation/onelook/rehearsal/REHEARSAL_LOG.txt` | 15,158 | `2454ee55e409905d3608a7d479eb1a634ddbd3f07de4261e7193e30731a5335d` |
| `stage4/innovation/onelook/rehearsal/REHEARSAL_RESULT.json` | 27,003 | `a23477d4587355c8d8d8c495e76a123861d7b168b8d0c0bbe0a2c3dc918a8196` |
| `stage4/innovation/onelook/rehearsal/RESULT_MANIFEST.md` | 1,556 | `6dc6198e3b4086c0d1a79774047bc855cafb54c9f21c6e450511e3242af0c296` |
| `stage4/innovation/onelook/rehearsal/fade/FADE_STDOUT.txt` | 9,626 | `1ad018a225c16c78d206122eb0ed41058d2a883ccefe970f34c28aa24588f0f9` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_Engine_ByCampaign.csv` | 6,024 | `1ef2c42c5139405316d18fc89eec2fc75d179c1f6a4184288f68bdef331cd868` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_Escalation_Tiers.csv` | 429 | `16b4b6f87c28682f8acaa8fdab0a32ff56219875ac211b6d9e0410896c987bef` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_PerCampaign.csv` | 959 | `0e9370e347281c75c3dbf53bb377b5f88403857fdc53cf7e9bba0186ffbf6bf0` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_Result.json` | 3,489 | `fc1f925a30fb93e65bf7af987265869a60ef16b0c1a19912f6a7a9b8147eec24` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_Risk_ActionSummary.csv` | 710 | `24ebbf2959c131afd3226645a8df6f8bf3333e149b62946b1594055d3b74e830` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_Risk_Evaluation.json` | 729 | `f0b2f4d1788b36e577493a72abd75c3cc8ab7f84796ea754897a087e28691a4f` |
| `stage4/innovation/onelook/rehearsal/fade/Rehearsal_Stage4_Holdout_Risk_TierDistribution.csv` | 305 | `b7275a01409651aaea549a27f5170cee01ecf922e6d8d24169c750cb2be08e48` |
| `stage4/innovation/onelook/sentinel_holdout.py` | 19,327 | `7d06aa5047961d4b43db27cd39811d9e1b6b5501408c22222058a540a18ef93d` |
| `stage4/innovation/onelook/staged_identity.py` | 9,296 | `982cb4542de6f33d05ca6e1d338176c242830c987bfed4be71ca05f645478f20` |
| `stage4/innovation/onelook/templates/COMPLIANCE_RESULT_TEMPLATE.md` | 1,655 | `d5000c43563fcb3bcc80659b969e9c51057311deb4ccd67ca1564da1ae2751ab` |
| `stage4/innovation/onelook/templates/FADE_RESULT_TEMPLATE.md` | 1,473 | `ae1c5063d9c9236f6781f83cc43a328fa532346c3078ba823eff4b8350931575` |
| `stage4/innovation/onelook/templates/SENTINEL_RESULT_TEMPLATE.md` | 3,393 | `28d6bafe04f2f88a3cb52dac4205be37a3fe1931300de97f9c22a32eff1c52d3` |
| `stage4/innovation/person_cluster.py` | 7,730 | `d05dc366521dab984bfd9afaaaca5a842ee71524d8adf0055804f6b6ac16216f` |
| `stage4/innovation/person_history.py` | 4,719 | `cf88b79dfc07e5530b824058e2a66744fa921fc01cf860029fe68c1782e2fac3` |
| `stage4/innovation/requirements.txt` | 170 | `45923269bab352379f6c429ec66be11f24a8cabe739fde0ad7201fbbc3dcadf7` |
| `stage4/innovation/run_final_onelook.py` | 32,692 | `0b10287bdcae4eb897da5f0a168fc0b2da403f3fb085e2921c7cd2a7997515ff` |
| `stage4/innovation/run_identity_audit.py` | 7,865 | `97ab7826e69f6a7640da698a7ab03ca9f8061cdc1a79f01d8a570876f625d09a` |
| `stage4/innovation/run_model_a.py` | 12,767 | `984fbefe81ae26423e6d4d2fa12a815cbfaafa5282e9a9d7bbc84a508c48916e` |
| `stage4/innovation/run_model_b.py` | 10,014 | `df2609385cfcd4499ff829a01d635d44d380a7ed9ca94c9db76e8bd036ea031a` |
| `stage4/innovation/run_model_c.py` | 12,063 | `0822e9ae2ebcfe266945c85e14aba2ba8e716268ff306b043ae4b1af7c48fd28` |
| `stage4/innovation/run_model_p.py` | 12,596 | `d6476b0eb4e91f85d20c021429e1414320dbc472cb5b8e921641bc5229edfa4c` |
| `stage4/innovation/run_revalidation_v2.py` | 13,820 | `8476c26d0511ae5b7d6d1dfeabdd87b7fdd790384d812f1fb1a3a553a8a6be8b` |
| `stage4/innovation/run_revalidation_v2b.py` | 9,634 | `1e2d5ed6d815edc27fac45204463e04f0660d0c09af945112c0ab39af050745a` |
| `stage4/innovation/sentinel/run_sentinel.py` | 9,693 | `3705253f7b62f2ad426619c1e165817a17f437fb4a37cc186e965bd2515154a0` |
| `stage4/innovation/sentinel/sentinel.py` | 9,368 | `3696b1c23a3c11bf1511c39d643d9b10fa84bb77fbd9f2e017e09fb85b7cc8bf` |
| `stage4/innovation/sentinel/sentinel_baseline_constants.json` | 2,239 | `029842ba890000836c8cd37c4c1d7cca131a578cfb45258f4c5585a5ad3b9d24` |
| `stage4/innovation/sentinel/sentinel_model_v1.json` | 7,169 | `08e21829d4a2d60c059ee476637c33b3907f105a77b58bb9ea2f6f2561f6c94e` |
| `stage4/innovation/sentinel/sentinel_model_v1_1.json` | 8,872 | `1766285b82c1b49c425a99fb7ec81b8cfffda76ffe1360ea20ec6af24dd3c297` |
| `stage4/innovation/sprint_base.py` | 3,535 | `9656032245268b7a933b3f61c28f9188c48e6ce3ffe6d1a11ad239bd4ea2c728` |
| `stage4/innovation/sprint_features.py` | 14,414 | `909f2244e7251b51386c25d66eeebf5560829a629337e2920b4abd584cecb0fd` |
| `stage4/innovation/tests/test_compliance.py` | 8,126 | `2609f40a972dea76b6ec5544c58be24e6eb6fc8df298e972985e3af446a7a628` |
| `stage4/innovation/tests/test_identity_and_sentinel.py` | 21,791 | `2e2b8feb35b761e2c607fc8858b7be493f55b0fbdaa0032dd9236ba8612cb69f` |
| `stage4/innovation/tests/test_onelook_runner.py` | 54,004 | `32438c2dc6e7f6e1f878dcc963fb8e8fef2bbe5ae93a14b7a20129dfbea4be58` |
| `stage4/innovation/tests/test_sprint_safeguards.py` | 13,665 | `a86967d5e15f32eb42835617d7e720a3ca09041aae83da7ab4dd2e1231bcf583` |
| `stage4/innovation/tests/test_userdata_loader.py` | 8,752 | `13ce82b00264031c4900a3347768eab8a2d4b1d53af73db59610e0bb18ef8df8` |
| `stage4/innovation/tests/test_userdata_schema_adapter.py` | 16,940 | `d89c139b0479fdfb657b888bb15c01a236449854754a370d2386f4ad0dd11c16` |
| `stage4/innovation/update_trials_log.py` | 7,552 | `de360dc8d754439d2a72ff6240adfec9334c3fdd953a041bc09be69aaba181b0` |

153 tracked files under `stage4/innovation/`.

## Not committed, on purpose

| what | where | why |
|---|---|---|
| person-id salt | `$C22_SPRINT_CACHE/person_salt.txt`, mode 0600 | committing it would make every `person_id` reversible by guessing addresses |
| account-keyed walk-forward frames | `$C22_SPRINT_CACHE/*.pkl` | keyed by real account ids |
| account-keyed Sentinel scores | wherever `--full-output-path` points, refused if inside the repository | same |
| raw emails | nowhere, ever | hashed on read inside `identity.load_user_data`, which returns no address |
