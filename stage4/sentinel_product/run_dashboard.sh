#!/usr/bin/env bash
# C22 Sentinel — Behavioural Risk Desk. Launches the local dashboard.
# Runs entirely on this machine. No campaign data leaves it.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m streamlit run dashboard.py \
  --server.headless false \
  --server.address localhost \
  --browser.gatherUsageStats false
