"""Regression tests pinning the FROZEN market-bar join behaviour to its documentation.

The frozen `market.attach` joins the newest bar whose timestamp is STRICTLY EARLIER than the
trade's opening time. It does NOT enforce `t_bar + 1min <= t_trade`. A bar stamped 10:31
covers 10:31:00-10:31:59 and only closes at 10:32:00, so a trade opening at 10:31:20 is joined
to the 10:31 bar -- the candle that CONTAINS the trade, carrying that candle's final OHLC.

That is a known live-time timing limitation. These tests exist so the behaviour and the
documentation can never drift apart silently again:

  * `test_frozen_attach_admits_the_containing_candle` proves what the frozen code does;
  * `test_documentation_states_the_limitation` proves every reviewer-facing document says so;
  * `test_no_document_claims_completed_bars_only` proves no document still claims otherwise.

Nothing here modifies the frozen feature construction, and nothing here recomputes any saved
result. Everything runs on constructed in-memory bars.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[3]
PRODUCT = REPO / "stage4" / "sentinel_product"
for p in (PRODUCT, REPO / "stage4" / "code", REPO / "stage4" / "innovation",
          REPO / "stage4" / "innovation" / "sentinel", REPO / "code"):
    sys.path.insert(0, str(p))

import market as MKT                                   # noqa: E402  the FROZEN module

# Pinned so that "the frozen module is not edited" is a checked fact, not a promise.
FROZEN_MARKET_SHA256 = "b992d82a2c9926a6b70a99bc72d6e3c4212cce670adad0dc38779cb583c1f089"


# --------------------------------------------------------------------------- behaviour

def _bars(stamps, close=2000.0):
    t = pd.to_datetime(list(stamps), utc=True)
    return pd.DataFrame({
        "t": t,
        "Close": [close + i for i in range(len(t))],
        "mkt_ret_15m": [0.0] * len(t),
        "mkt_vol_30m": [0.001 * (i + 1) for i in range(len(t))],
    })


def _trades(stamps):
    return pd.DataFrame({"openDateTime": pd.to_datetime(list(stamps), utc=True)})


def test_frozen_attach_admits_the_containing_candle():
    """A trade at 10:31:20 is joined to the 10:31 bar, which closes at 10:32:00.

    This is the limitation, demonstrated rather than asserted about. If a future change ever
    makes the frozen join enforce `t_bar + 1min <= t_trade`, this test fails and the
    documentation must be revised with it.
    """
    bars = _bars(["2026-03-02 10:29", "2026-03-02 10:30", "2026-03-02 10:31"])
    out = MKT.attach(_trades(["2026-03-02 10:31:20"]), bars)
    age = out["mkt_bar_age_min"].iloc[0]
    assert age == pytest.approx(20 / 60.0), (
        f"expected the 10:31 bar (age {20/60:.4f} min), got age {age}")
    assert age < 1.0, "a bar younger than one minute means the containing candle was used"


@pytest.mark.parametrize("secs,expected_min", [(1, 1 / 60), (30, 30 / 60), (59, 59 / 60)])
def test_any_sub_minute_offset_uses_the_containing_candle(secs, expected_min):
    bars = _bars(["2026-03-02 10:30", "2026-03-02 10:31"])
    out = MKT.attach(_trades([f"2026-03-02 10:31:{secs:02d}"]), bars)
    assert out["mkt_bar_age_min"].iloc[0] == pytest.approx(expected_min)


def test_exactly_on_the_stamp_falls_back_to_the_previous_bar():
    """`allow_exact_matches=False` is the one part of the rule that does hold."""
    bars = _bars(["2026-03-02 10:30", "2026-03-02 10:31"])
    out = MKT.attach(_trades(["2026-03-02 10:31:00"]), bars)
    assert out["mkt_bar_age_min"].iloc[0] == pytest.approx(1.0)


def test_mkt_vol_30m_is_the_containing_candle_s_value():
    """The limitation reaches `mkt_vol_30m`, not only the bar-age feature."""
    bars = _bars(["2026-03-02 10:30", "2026-03-02 10:31"])
    out = MKT.attach(_trades(["2026-03-02 10:31:20"]), bars)
    assert out["mkt_vol_30m"].iloc[0] == pytest.approx(bars["mkt_vol_30m"].iloc[1])


def test_the_two_affected_features_are_the_ones_sentinel_consumes():
    import sprint_features as SF
    assert set(SF.MARKET_FEATURES) == {"mkt_vol_30m", "mkt_bar_age_min"}


# --------------------------------------------------------------------------- documentation

DOCS_THAT_MUST_DISCLOSE = [
    "docs/MODEL_CARD.md",
    "docs/LIMITATIONS_AND_RESPONSIBLE_USE.md",
    "docs/INPUT_DATA_CONTRACT.md",
    "docs/ARCHITECTURE.md",
    "docs/TECHNICAL_INTEGRATION_GUIDE.md",
]

# Every reviewer-facing document that describes the market join. The frozen research modules
# are excluded on purpose: `stage4/code/market.py` carries an inaccurate docstring and is not
# modified because it is frozen, and the directional-fade sprint documents a DIFFERENT,
# genuinely stricter anchor that it built for itself.
SCANNED_DOCS = sorted(
    [PRODUCT / d for d in DOCS_THAT_MUST_DISCLOSE]
    + [PRODUCT / "docs" / "C22_Sentinel_Shadow_Pilot.md",
       PRODUCT / "docs" / "BUSINESS_USER_GUIDE.md",
       PRODUCT / "README.md",
       PRODUCT / "presentation" / "DEMO_SCRIPT.md",
       PRODUCT / "presentation" / "OWNER_CHEAT_SHEET.md",
       REPO / "stage4" / "submission_final" / "report_source" / "report.md",
       REPO / "stage4" / "submission_final" / "qa" / "DEMO_SCRIPT.md",
       REPO / "stage4" / "submission_final" / "qa" / "OWNER_CHEAT_SHEET.md"])

# Phrasings that assert the stricter rule the frozen code does not implement.
FALSE_CLAIMS = [
    re.compile(r"in-progress minute is never (used|visible)", re.I),
    re.compile(r"completed (market )?bars only", re.I),
    re.compile(r"completed market bars only", re.I),
    re.compile(r"only fully closed (bars|candles) are used", re.I),
]


@pytest.mark.parametrize("rel", DOCS_THAT_MUST_DISCLOSE)
def test_documentation_states_the_limitation(rel):
    t = (PRODUCT / rel).read_text()
    assert "strictly earlier" in t.lower(), f"{rel} does not state the actual join rule"
    assert "mkt_vol_30m" in t and "mkt_bar_age_min" in t, \
        f"{rel} does not name both affected frozen features"
    assert re.search(r"has not been quantified|not been quantified", t, re.I), \
        f"{rel} does not say the PR-AUC effect is unquantified"
    assert re.search(r"fully closed candles|completed-candle cutoff", t, re.I), \
        f"{rel} does not state the remediation C22 must apply before shadow use"


def test_no_document_claims_completed_bars_only():
    bad = []
    for p in SCANNED_DOCS:
        if not p.is_file():
            continue
        text = p.read_text()
        for pat in FALSE_CLAIMS:
            for m in pat.finditer(text):
                line = text[:m.start()].count("\n") + 1
                bad.append(f"{p.relative_to(REPO)}:{line}: {m.group(0)!r}")
    assert not bad, "unsupported completed-candle claims survive:\n" + "\n".join(bad)


def test_the_frozen_module_is_untouched():
    """The inaccurate docstring in the frozen module is DISCLOSED, not edited."""
    import hashlib
    src_bytes = (REPO / "stage4" / "code" / "market.py").read_bytes()
    assert hashlib.sha256(src_bytes).hexdigest() == FROZEN_MARKET_SHA256, (
        "stage4/code/market.py changed; it is frozen and its inaccurate docstring is "
        "disclosed rather than edited")
    src = src_bytes.decode()
    assert "THE ONLY RULE" in src, "the frozen module's docstring was altered"
    assert "allow_exact_matches=False" in src, "the frozen join was altered"
