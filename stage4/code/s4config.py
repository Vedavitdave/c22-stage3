"""Stage 4 constants. Single source of truth; nothing here is tuned on outcomes.

Every value is either (a) inherited unchanged from the locked Stage 3 protocol,
(b) directed by C22's Stage 3 feedback, or (c) calibrated on campaigns 33-66
using COVERAGE ONLY -- never profit, reverseProfit, or backtest performance.
The provenance of each block is stated in the comment above it.
"""
from __future__ import annotations

SPEC_VERSION = "C22_Stage4_Protocol_READY_FOR_LOCK_v1.0"
MODEL_VERSION = "4.0.0"

# --- inherited unchanged from Stage 3 (spec v1.9) ----------------------------
START_BALANCE = 5_000.0
BREACH_EQUITY = 4_800.0            # 4% max drawdown
COST_PER_LOT = 7.0                 # ALREADY inside reverseProfit; never subtract twice
SEED = 42
N_BOOT = 2000
ALPHA = 0.05
K_SHRINK = 3                       # declared, never tuned (Stage 3 D3)

# The current-trade column allowlist. Deliberately IDENTICAL to Stage 3's:
# a smaller allowlist is a stronger guard, and Stage 4's primary rule needs
# nothing more. Current openPrice would be admissible but is not required, so
# it stays out.
ALLOWED_CURRENT_COLS = ["accountId", "campaign", "openDateTime", "amount", "side"]

# Never permitted as a CURRENT-trade predictor, in any form.
BANNED_CURRENT_COLS = [
    "slPrice", "tpPrice", "closePrice", "closeDateTime", "durationSec",
    "profit", "netProfit", "commission", "swap", "reverseProfit", "pl_per_lot",
]

# --- eras ---------------------------------------------------------------------
DEV_CAMPAIGNS = list(range(33, 67))        # 33-66 development (53-66 previously opened)
HOLDOUT_CAMPAIGNS = list(range(67, 83))    # 67-82 sealed one-look evidence
PREVIOUSLY_OPENED_DEV = list(range(53, 67))  # must be disclosed everywhere

# --- primary strategy: the loss-state size gate (C22-directed) ---------------
# Pre-declared candidate grid. Fixed BEFORE any coverage was computed; the
# selection rule below is evaluated over exactly this grid and nothing else.
SIZE_RATIO_GRID = [1.0, 1.1, 1.2, 1.25, 1.3, 1.4, 1.5, 1.6, 1.75, 2.0, 2.5, 3.0]

COVERAGE_TARGET = 0.125            # C22 asked for ~10-15%; 12.5% is the midpoint
COVERAGE_BAND = (0.10, 0.15)       # C22-directed admissible band

# Calibrated on campaigns 33-66 by COVERAGE ONLY (see stage4/trials log).
# Selection rule, pre-declared and deterministic:
#   1. keep grid values whose all-trade coverage on 33-66 falls in COVERAGE_BAND
#   2. among those, minimise |coverage - COVERAGE_TARGET|
#   3. tie-break A: prefer the value with fewer decimal places (operational roundness)
#   4. tie-break B: prefer the larger threshold (more escalation required)
# CALIBRATED 2026-09-09 on campaigns 33-66 by coverage alone, before any effect,
# variance or power number for this rule had been computed. Coverage 12.145% of
# all 46,520 development trades (14.731% of the 38,355 history-eligible ones),
# 5,650 trades across 496 accounts. 1.3 wins on the primary criterion
# (|coverage - 12.5%| = 0.355pp, versus 0.376pp for 1.25) and would also win on
# both tie-breaks, so the choice does not depend on the order of the rules.
SIZE_RATIO_THRESHOLD: float = 1.3

# --- statistical protocol (inherited from Stage 3, family size changed) ------
# Stage 3 ran a four-test Holm family. Stage 4's confirmatory family is exactly
# ONE test, so Holm at family size 1 is identical to an uncorrected alpha=0.05.
CONFIRMATORY_FAMILY_SIZE = 1
# Stage 3 required >= 9 of 14 evaluation campaigns positive. Stage 4 has 16, so
# the SAME PROPORTION is carried over rather than a same-looking count, and it is
# rounded UP so the requirement is never silently loosened:
#   ceil(9/14 * 16) = ceil(10.29) = 11 of 16.
# Expressing it as a proportion also keeps the rule meaningful when it is applied
# to the 34-campaign development era, where a fixed "11" would be trivial.
CAMPAIGN_SIGN_PROPORTION = 9 / 14
CAMPAIGN_SIGN_MIN = 11             # of 16 holdout campaigns
N_HOLDOUT_CAMPAIGNS = 16
MIN_COVERAGE_FOR_VERDICT = 0.05    # below this the primary is UNDERPOWERED-BY-COVERAGE

# --- economic materiality floor ----------------------------------------------
# reverseProfit is ALREADY net of the master spread, C22's execution spread and
# C22's commission (C22 glossary). The true break-even is therefore EXACTLY ZERO
# and the $7/lot must never be subtracted again.
#
# The supplied materials contain no incremental operating cost per faded lot, so
# no cost-derived positive floor can be honestly computed. MATERIALITY_FLOOR is
# therefore a DECLARED SAFETY MARGIN, not a derived cost: one further unit of the
# execution cost C22 already charges ($7/lot), covering slippage, capacity and
# monitoring that reverseProfit does not represent. It is pre-declared, round,
# and independent of any Stage 4 outcome.
MATERIALITY_FLOOR_PER_LOT = 7.00
MATERIALITY_FLOOR_BASIS = (
    "declared safety margin = one further unit of C22's own $7/lot execution "
    "cost; NOT a cost derived from the supplied data. Break-even is exactly zero "
    "because reverseProfit is already net of spreads and commission."
)

# --- Stage 2 motivating hypothesis (exploratory; NOT a validated result) -----
STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT = 35.83
STAGE2_LOSS_STATE_AFTER_WIN_PER_LOT = -52.15

# --- market-state features (causal, strictly pre-entry) ----------------------
MKT_VOL_WINDOW_MIN = 30
MKT_RET_WINDOW_MIN = 15
