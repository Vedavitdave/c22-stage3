# Fresh-environment proof

Generated 2026-09-16 05:24:36 UTC by `evidence/fresh_env_proof.py`, running inside the environment it describes.

The environment was built from the committed requirement files and nothing else:

```bash
uv venv --python 3.10.12 /tmp/fresh
uv pip install --python /tmp/fresh/bin/python \
    -r stage4/sentinel_product/requirements.txt \
    -r stage4/sentinel_product/requirements-dev.txt
/tmp/fresh/bin/python stage4/sentinel_product/evidence/fresh_env_proof.py
```

## Runtime

* Python **3.10.12** (CPython, aarch64)
* interpreter: a virtual environment built from the committed requirement files

| package | version |
|---|---|
| pandas | `2.3.3` |
| numpy | `2.2.6` |
| scikit-learn | `1.7.2` |
| scipy | `1.15.3` |
| openpyxl | `3.1.5` |
| streamlit | `1.64.0` |
| plotly | `7.1.0` |
| pytest | `9.1.1` |

## Checks

| check | result | detail |
|---|---|---|
| the API imports and the frozen model verifies | **PASS** | model_sha256 07682fe5f1562d05… verified |
| the CLI starts | **PASS** | score_campaign.py --help exits 0 |
| the CLI scores the synthetic campaign end to end | **PASS** | exit 0, wrote 5 file(s) |
| the synthetic demo completes | **PASS** | exit 0 |
| the dashboard starts | **PASS** | script executes with no input and no exception |
| all seven tabs render in POST-CAMPAIGN mode | **PASS** | 7 tabs |
| all seven tabs render in LIVE SHADOW mode | **PASS** | 7 tabs |
| no dashboard exception in either mode | **PASS** | both modes clean |
| the breach-proxy timestamp marker renders | **PASS** | 1 timestamped marker(s) at 2026-04-06T12:10:00+00:00, labelled, 7 figure spec(s) serialised |
| a broken schema fails closed with a visible error | **PASS** | refusal shown, no partial table |
| the app depends on no undeclared package | **PASS** | 25 distinct imports, all stdlib, declared or local |
| the canonical score digest matches the pinned baseline | **PASS** | a8a2741aad055ef3b0ea3edd… on this runtime too |

**12 of 12 checks passed.**
