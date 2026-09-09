"""Stage 4 constants. Single source of truth; nothing here is tuned on outcomes.

Every value is either (a) inherited unchanged from the locked Stage 3 protocol,
(b) directed by C22's Stage 3 feedback, or (c) calibrated on campaigns 33-66
using COVERAGE ONLY -- never profit, reverseProfit, or backtest performance.
The provenance of each block is stated in the comment above it.
"""
from __future__ import annotations

SPEC_VERSION = "C22_Stage4_Protocol_READY_FOR_LOCK_v1.1"
MODEL_VERSION = "4.1.0"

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

COVERAGE_TARGET = 0.125            # ~10-15% was C22's target; 12.5% is its midpoint
COVERAGE_BAND = (0.10, 0.15)       # REPORTED, no longer a hard filter -- see below

# C22 clarified (9 Sep): 10-15% coverage was a TARGET, not a strict requirement. Its
# purpose was to avoid Stage 3's enormous MDE at 1-2% coverage, not to fence off a range.
# The band is therefore reported for context but no longer filters the grid; the rule is
# simply "closest to the 12.5% target". Removing the filter does not change the answer --
# 1.3 wins on distance to target with or without it -- which is worth stating precisely
# because a rule change that happens to leave the result untouched is the only kind that
# can be adopted after the fact without contaminating anything.
COVERAGE_BAND_IS_A_HARD_FILTER = False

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

# --- the PRIMARY BUSINESS ESTIMAND (C22 ruling, 9 Sep) -----------------------
# Lot-weighted per-lot reverse profit on the selected set:
#     sum(reverseProfit over selected) / sum(amount over selected)
# This is the dollars per lot C22's book actually earns. Protocol v1.0 made the
# equal-trade-weighted mean primary (inherited from Stage 3); that gave a 0.02-lot
# ticket the same say as a 0.63-lot ticket while the small ticket's per-lot figure
# is roughly thirty times noisier. The equal-weighted mean is retained as a
# labelled SECONDARY comparability readout against Stage 3, and carries no verdict.
PRIMARY_ESTIMAND = "lot_weighted_per_lot"
PRIMARY_ESTIMAND_FORMULA = "sum(reverseProfit) / sum(amount) over the selected trades"

# --- the ONE pre-registered secondary confirmatory test (C22 ruling, 9 Sep) ---
# Within the locked gate, does per-lot reverse profit RISE with escalation?
#   x = log(size_ratio), y = reverseProfit / amount, weights w = amount
#   statistic = weighted least-squares slope of y on x
#   uncertainty = bootstrap clustered by account/person, B = 2000, seed = 42
#   hypothesis = ONE-SIDED, positive direction
# Retained only if the pre-registered concentration check passes; see
# stage4/spec/C22_Stage4_ConcentrationCheck_PREREGISTERED.md.
SECONDARY_SLOPE_ALPHA = 0.05
SECONDARY_SLOPE_ONE_SIDED = True

# Descriptive escalation tiers, reported with confidence intervals. NO verdict is
# attached to any tier and the table cannot replace the primary result.
ESCALATION_TIERS = [(1.3, 2.0), (2.0, 2.5), (2.5, float("inf"))]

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

# The after-a-WIN counterpart of the gate, registered by C22 as a DO-NOT-FADE
# result: same escalation, prior trade won. Reported historically and evaluated
# descriptively in the Stage 4 run. It is NOT a confirmatory profit test and no
# verdict attaches to it.
AFTER_WIN_IS_CONFIRMATORY = False
N_HOLDOUT_CAMPAIGNS = 16
MIN_COVERAGE_FOR_VERDICT = 0.05    # below this the primary is UNDERPOWERED-BY-COVERAGE

# --- the economic hurdle: EXACTLY ZERO ---------------------------------------
# C22 ruled (9 Sep 2026): the $7/lot cost is ALREADY inside reverseProfit, and the
# additional $7/lot materiality floor proposed in protocol v1.0 is REMOVED
# EVERYWHERE. There is no second hurdle. Fade value clears the bar when it is
# above zero, full stop. Do not subtract $7 and do not require another $7.
#
# This constant exists so the intent is explicit in code rather than implied by
# the absence of one, and so a test can assert it stays zero.
ECONOMIC_HURDLE_PER_LOT = 0.0
ECONOMIC_HURDLE_BASIS = (
    "exactly zero. reverseProfit is already net of the master spread, C22's "
    "execution spread and C22's commission (C22 glossary), so break-even IS zero. "
    "The $7/lot is inside the number and is never subtracted or required again. "
    "The additional materiality floor proposed in protocol v1.0 was removed by "
    "C22's ruling of 9 September 2026."
)

# --- Stage 2 motivating hypothesis (exploratory; NOT a validated result) -----
STAGE2_LOSS_STATE_AFTER_LOSS_PER_LOT = 35.83
STAGE2_LOSS_STATE_AFTER_WIN_PER_LOT = -52.15

# --- market-state features (causal, strictly pre-entry) ----------------------
MKT_VOL_WINDOW_MIN = 30
MKT_RET_WINDOW_MIN = 15
