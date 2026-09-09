"""The unified C22 Behavioural Risk and Fade Decision Engine.

Two properties matter more than the rest, and both are C22's explicit constraints:
the risk tier must NOT change the primary statistical fade verdict, and the
integration must NOT amount to a second confirmatory test. Everything else here
checks that the fixed action matrix is total, ordered sensibly, and puts
abstention ahead of every automated action.
"""
import numpy as np
import pandas as pd
import pytest

import breach_score as bs
import decision_engine as de
import strategy
from features import build_entry_features
from s4config import ALLOWED_CURRENT_COLS, SIZE_RATIO_THRESHOLD
from synth import make_panel

import model as s3model
from config import ALLOWED_CURRENT_COLS as S3_COLS

TAU = SIZE_RATIO_THRESHOLD


@pytest.fixture(scope="module")
def engine():
    panel = make_panel(seed=5, n_accounts=12)
    feats = build_entry_features(panel[ALLOWED_CURRENT_COLS], panel)
    gate = strategy.gate_mask(feats, TAU)
    hist = s3model.build_history(panel)
    geom = s3model.predict_all(hist[S3_COLS], hist, s3model.fit_cohort(hist), mmap=None)
    const = bs.fit_constants(feats, geom, None, 0.0005, TAU)
    risk = bs.score(feats, geom, None, const)
    return panel, feats, gate, risk, de.decide(feats, gate, risk, TAU)


# --- the two constraints C22 set --------------------------------------------------

def test_the_engine_reports_the_locked_gate_and_cannot_alter_it(engine):
    _, _, gate, _, dec = engine
    assert (dec["fade_eligible"].to_numpy() == gate.to_numpy()).all()
    assert int(dec["fade_eligible"].sum()) == int(gate.sum())


def test_no_risk_tier_can_promote_a_trade_into_the_fade_set(engine):
    """Raise every trade to CRITICAL: the fade set must not gain a single row."""
    _, feats, gate, risk, dec = engine
    hot = risk.copy()
    hot["tier"] = "CRITICAL"
    hot["breach_risk_points"] = 100
    hot["abstain"] = False
    after = de.decide(feats, gate, hot, TAU)
    assert (after["fade_eligible"].to_numpy() == dec["fade_eligible"].to_numpy()).all()


def test_no_risk_tier_can_demote_a_trade_out_of_the_fade_set(engine):
    _, feats, gate, risk, dec = engine
    cold = risk.copy()
    cold["tier"] = "NORMAL"
    cold["breach_risk_points"] = 0
    after = de.decide(feats, gate, cold, TAU)
    assert (after["fade_eligible"].to_numpy() == dec["fade_eligible"].to_numpy()).all()


def test_the_engine_emits_no_profit_statistic(engine):
    """An operational integration, not a second confirmatory test."""
    _, _, _, _, dec = engine
    forbidden = ("reverseProfit", "profit", "netProfit", "per_lot", "p_value",
                 "effect", "verdict", "ci_low", "ci_high")
    for c in dec.columns:
        assert not any(f.lower() in c.lower() for f in forbidden), c


# --- the fixed action matrix -------------------------------------------------------

@pytest.mark.parametrize("fade,extreme,tier,expected", [
    (False, False, "NORMAL",   "NO_ACTION"),
    (False, False, "ELEVATED", "NO_ACTION"),
    (False, False, "HIGH",     "MONITOR_ACCOUNT"),
    (False, False, "CRITICAL", "MONITOR_ACCOUNT"),
    (False, True,  "ELEVATED", "NO_ACTION"),
    (False, True,  "CRITICAL", "MONITOR_ACCOUNT"),
    (True,  False, "NORMAL",   "STANDARD_FADE_CANDIDATE"),
    (True,  False, "ELEVATED", "STANDARD_FADE_CANDIDATE"),
    (True,  False, "HIGH",     "PRIORITY_FADE_CANDIDATE"),
    (True,  False, "CRITICAL", "PRIORITY_FADE_CANDIDATE"),
    (True,  True,  "ELEVATED", "STANDARD_FADE_CANDIDATE"),
    (True,  True,  "HIGH",     "STRONGEST_ALERT"),
    (True,  True,  "CRITICAL", "STRONGEST_ALERT"),
])
def test_the_action_matrix_is_exactly_as_declared(fade, extreme, tier, expected):
    assert de.resolve_action(fade, extreme, tier) == expected


@pytest.mark.parametrize("fade", [True, False])
@pytest.mark.parametrize("extreme", [True, False])
def test_abstention_beats_every_other_cell(fade, extreme):
    """'We cannot score this account' is never 'this account is fine'."""
    assert de.resolve_action(fade, extreme, "ABSTAIN") == "ABSTAIN_FROM_AUTOMATION"


def test_the_matrix_is_total_over_every_reachable_combination():
    for fade in (True, False):
        for extreme in (True, False):
            for tier in ("NORMAL", "ELEVATED", "HIGH", "CRITICAL", "ABSTAIN"):
                assert de.resolve_action(fade, extreme, tier) in de.ACTIONS


def test_every_action_has_a_human_readable_note(engine):
    _, _, _, _, dec = engine
    assert dec["action_note"].notna().all()
    assert (dec["action_note"].str.len() >= len("No action.")).all()


# --- the output contract ------------------------------------------------------------

def test_the_engine_emits_every_field_c22_asked_for(engine):
    _, _, _, _, dec = engine
    for c in ["fade_eligible", "escalation_ratio", "escalation_band", "fade_strength",
              "risk_score", "risk_tier", "confidence", "supporting_history_trades",
              "reason_codes", "recommended_action", "abstain"]:
        assert c in dec.columns, c


def test_abstaining_rows_are_never_routed_to_automation(engine):
    _, _, _, _, dec = engine
    ab = dec[dec.abstain]
    assert len(ab)
    assert (ab.recommended_action == "ABSTAIN_FROM_AUTOMATION").all()


def test_fade_eligible_rows_carry_the_fade_reason_code(engine):
    _, _, _, _, dec = engine
    f = dec[dec.fade_eligible]
    if len(f):
        assert f.reason_codes.str.contains("FADE_GATE").all()
        assert f.reason_codes.str.contains("ESCALATION_").all()


def test_escalation_band_boundaries():
    assert de.escalation_band(1.2, 1.3) == "BELOW_GATE"
    assert de.escalation_band(1.3, 1.3) == "BELOW_GATE"      # strict >
    assert de.escalation_band(1.9, 1.3) == "1.3x-2.0x"
    assert de.escalation_band(2.0, 1.3) == "1.3x-2.0x"
    assert de.escalation_band(2.4, 1.3) == "2.0x-2.5x"
    assert de.escalation_band(2.5, 1.3) == "2.0x-2.5x"
    assert de.escalation_band(2.6, 1.3) == ">2.5x"
    assert de.escalation_band(float("nan"), 1.3) == "UNKNOWN"


# --- the pre-registered risk evaluation ---------------------------------------------

def test_risk_evaluation_reports_everything_the_plan_requires(engine):
    panel, _, _, _, dec = engine
    ev = de.evaluate_risk_prototype(dec, bs.breach_proxy_label(panel))
    for k in ["tier_distribution", "abstention_rate", "confidence_distribution",
              "ordering", "live_tier_rates", "action_summary", "note"]:
        assert k in ev, k
    d = ev["tier_distribution"]
    for c in ["n_trades", "proxy_breach_rate", "share_pct", "median_history"]:
        assert c in d.columns, c
    assert "PROXY" in ev["note"] and "never calibrated probabilities" in ev["note"]


@pytest.mark.parametrize("rates,expected", [
    ({"NORMAL": 10, "ELEVATED": 20, "HIGH": 30, "CRITICAL": 40}, "REPRODUCES"),
    ({"NORMAL": 10, "ELEVATED": 30, "HIGH": 20, "CRITICAL": 40}, "PARTIALLY REPRODUCES"),
    ({"NORMAL": 40, "ELEVATED": 30, "HIGH": 20, "CRITICAL": 10}, "DOES NOT REPRODUCE"),
])
def test_the_ordering_check_classifies_as_pre_registered(rates, expected):
    """Built so a failure to reproduce is reportable, not quietly rescuable."""
    rows, proxy = [], []
    for tier, rate in rates.items():
        for i in range(100):
            rows.append(dict(risk_tier=tier, risk_score=1, abstain=False,
                             confidence="HIGH", supporting_history_trades=5,
                             recommended_action="NO_ACTION"))
            proxy.append(i < rate)
    dec = pd.DataFrame(rows)
    ev = de.evaluate_risk_prototype(dec, pd.Series(proxy, index=dec.index))
    assert ev["ordering"] == expected
