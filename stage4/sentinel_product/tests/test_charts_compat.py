"""The breach-proxy marker must render on every Plotly version this product declares.

`add_vline(x=<Timestamp>, annotation_text=...)` does integer arithmetic on the x value while
positioning the annotation, which raises on Plotly 5.x against modern pandas:

    TypeError: Addition/subtraction of integers and integer-arrays with Timestamp is no
    longer supported.

That killed the post-campaign Account Risk Journey tab for any account with a breach-proxy
time. It passed during development only because the installed Plotly happened to be 7.x,
while the requirements file permitted `plotly>=5.20`. These tests pin the behaviour and,
just as importantly, assert the product never goes back to the call that broke it.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pytest

REPO = Path(__file__).resolve().parents[3]
PRODUCT = REPO / "stage4" / "sentinel_product"
sys.path.insert(0, str(PRODUCT))

from sentinel_desk.charts import add_timestamp_vline    # noqa: E402

WHEN = pd.Timestamp("2026-04-06 09:30:00", tz="UTC")


def _fig():
    f = go.Figure()
    f.add_trace(go.Scatter(
        x=pd.to_datetime(["2026-04-06 09:00", "2026-04-06 10:00"], utc=True), y=[1.0, 2.0]))
    return f


def test_a_timestamped_marker_renders_without_arithmetic_on_a_timestamp():
    f = add_timestamp_vline(_fig(), WHEN, label="breach proxy")
    shapes = list(f.layout.shapes)
    assert len(shapes) == 1 and shapes[0].type == "line"
    assert shapes[0].x0 == shapes[0].x1 == WHEN.isoformat(), (
        "the x position must be an ISO-8601 string, not a Timestamp or an epoch integer")
    assert shapes[0].yref == "paper", "the line must span the plot regardless of the y range"


def test_the_label_is_placed_as_a_separate_annotation():
    f = add_timestamp_vline(_fig(), WHEN, label="breach proxy")
    anns = list(f.layout.annotations)
    assert len(anns) == 1
    assert anns[0].text == "breach proxy"
    assert anns[0].x == WHEN.isoformat()


def test_the_figure_serialises(): 
    """to_json is what Streamlit does to send the chart to the browser."""
    add_timestamp_vline(_fig(), WHEN, label="breach proxy").to_json()


def test_a_naive_timestamp_and_a_string_both_work():
    for when in (pd.Timestamp("2026-04-06 09:30:00"), "2026-04-06 09:30:00"):
        f = add_timestamp_vline(_fig(), when, label="x")
        assert list(f.layout.shapes)[0].x0.startswith("2026-04-06T09:30:00")


def test_a_null_timestamp_is_refused_rather_than_drawn_somewhere_arbitrary():
    with pytest.raises(ValueError):
        add_timestamp_vline(_fig(), pd.NaT, label="breach proxy")


def test_no_label_means_no_annotation():
    f = add_timestamp_vline(_fig(), WHEN)
    assert len(list(f.layout.shapes)) == 1
    assert not list(f.layout.annotations)


def test_the_dashboard_does_not_use_add_vline_anywhere():
    """The regression guard. add_vline on a timestamp is the call that broke."""
    src = (PRODUCT / "dashboard.py").read_text()
    # the CALL, not the word: a comment explaining why it is avoided is fine
    assert ".add_vline(" not in src, (
        "dashboard.py calls add_vline again -- it raises on Plotly 5.x when x is a Timestamp")
    assert "add_timestamp_vline(" in src


def test_the_declared_plotly_version_is_exact():
    req = (PRODUCT / "requirements.txt").read_text()
    lines = [ln.strip() for ln in req.splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    for pkg in ("plotly", "streamlit", "pandas", "numpy", "scikit-learn", "scipy",
                "openpyxl"):
        matching = [ln for ln in lines if ln.lower().replace("_", "-").startswith(pkg)]
        assert matching, f"{pkg} is not declared in requirements.txt"
        assert all("==" in ln and ">=" not in ln for ln in matching), (
            f"{pkg} is not pinned to an exact version: {matching}. A range is not a pin, and "
            f"this is exactly how the Plotly 5.x crash reached a 'tested' product.")
