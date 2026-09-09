"""Single source of truth for every business constant.

If C22 revises a number, it changes here and nowhere else. Hard-coding these
inline across the codebase is how analyses silently disagree with each other.
"""

from pathlib import Path

# --- paths -------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
TRADES_DIR = ROOT / "C22 x VeNTUre 2026" / "Datasets" / "User Trades"
OUT_DIR = ROOT / "c22_stage2" / "output"

# --- challenge rules (Trading Challenge Phase 1 Rules.png) -------------
START_BALANCE = 5_000.0  # C22 confirmed by email, 2026-08-04
PROFIT_TARGET_PCT = 0.08  # +8%  -> $5,400
MAX_DRAWDOWN_PCT = 0.04  # -4%  -> $4,800
TARGET_EQUITY = START_BALANCE * (1 + PROFIT_TARGET_PCT)
BREACH_EQUITY = START_BALANCE * (1 - MAX_DRAWDOWN_PCT)

# Rule B (anti-martingale, hard breach): trade > 2.5x average lot of prior trades
RULE_B_MULTIPLE = 2.5

# --- cost model (C22_Spread_Explainer.pdf; confirmed by email) ---------
# reverseProfit = -profit - amount * COST_PER_LOT
# The $7 is SLAVE_COMMS: commission on C22's real-market reverse execution.
# The -7 MASTER_SPREAD credit cancels the +7 SLAVE_SPREAD entry gap.
COST_PER_LOT = 7.0

# Campaigns whose CSV export mangled ID columns into scientific notation.
# C22 re-issued these as .xlsx; the corrupt .csv files remain in the folder.
XLSX_PREFERRED_CAMPAIGNS = {41, 66}

# --- validation --------------------------------------------------------
MIN_TRAIN_CAMPAIGNS = 8  # walk-forward warm-up before first test fold
N_BOOTSTRAP = 2000
RANDOM_SEED = 42
