"""Business constants and locked validation parameters for the C22 Stage 3 submission.

Single source of truth. Every value here is FROZEN from campaigns <= 52 or declared in
C22_Stage3_Validation_Spec_LOCKED_v1.9.md. Nothing here may be tuned.
No absolute paths: the trades directory is always supplied as an argument.
"""
from __future__ import annotations

# --- challenge rules (C22 confirmed) ---------------------------------------
START_BALANCE      = 5_000.0
PROFIT_TARGET_PCT  = 0.08
MAX_DRAWDOWN_PCT   = 0.04
TARGET_EQUITY      = START_BALANCE * (1 + PROFIT_TARGET_PCT)
BREACH_EQUITY      = START_BALANCE * (1 - MAX_DRAWDOWN_PCT)

# reverseProfit = -profit - amount * COST_PER_LOT. The $7/lot is ALREADY inside the
# target: the hurdle is exactly zero and $7 is NEVER subtracted a second time.
COST_PER_LOT       = 7.0

# --- data quirks ------------------------------------------------------------
# C22 re-issued these campaigns as .xlsx after the .csv export mangled ID columns.
XLSX_PREFERRED_CAMPAIGNS = {41, 66}
ID_COLS = ["accountId", "closeTradeId", "positionId", "closeOrderId", "openOrderId"]

# --- locked validation constants (spec v1.9) --------------------------------
TRAIN_MAX_CAMPAIGN = 52
EVAL_CAMPAIGNS     = list(range(53, 67))       # 53..66
K_SHRINK           = 3                          # declared, never tuned
K_ROBUST           = (1, 3, 10)
PRESENCE_CUT       = 0.5
M_MIN_SUPPORT      = 50
M_THRESHOLD        = 1.5
FLOOR_PER_LOT      = 26.00                      # governs C2 ONLY
X1_ORIGINAL_PER_LOT = 104.17
CAMPAIGN_SIGN_MIN  = 9
ALPHA              = 0.05
SEED               = 42
N_BOOT             = 2000

# --- frozen operational decision (Stage 3 route: report the negative result) --
DECISION_NO_ACTION = "NO_ACTION"
REASON_NO_SIGNAL   = "NO_SIGNAL_VALIDATED"

MODEL_VERSION = "1.0.0"
SPEC_VERSION  = "C22_Stage3_Validation_Spec_LOCKED_v1.9"

# --- current-trade column allowlist (spec 1a) -------------------------------
# The ONLY columns the current-trade feature function may receive.
ALLOWED_CURRENT_COLS = ["accountId", "campaign", "openDateTime", "amount", "side"]

# Never permitted as a CURRENT-trade predictor, in any form (spec 1b).
BANNED_CURRENT_COLS = [
    "slPrice", "tpPrice", "closePrice", "closeDateTime", "durationSec",
    "profit", "netProfit", "commission", "swap", "reverseProfit", "pl_per_lot",
]
