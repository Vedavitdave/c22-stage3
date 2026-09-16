"""Chart helpers that behave the same across the Plotly versions this product supports.

Only one thing lives here, and it exists because of a real crash rather than a preference.

`plotly.graph_objects.Figure.add_vline(x=<pandas Timestamp>, annotation_text=...)` does
integer arithmetic on the x value while placing the annotation. On Plotly 5.x that raises

    TypeError: Addition/subtraction of integers and integer-arrays with Timestamp is no
    longer supported.

against modern pandas, so the post-campaign Account Risk Journey tab -- the only place the
product draws a vertical line at a timestamp -- died on any account that had a breach-proxy
time. It worked on the newer Plotly installed during development and would have failed on any
environment resolving the `plotly>=5.20` range to a 5.x release, which is what the product's
requirements file permitted at the time.

The fix is to place the line and its label explicitly. A shape and an annotation take the
x value as an ISO-8601 string, so no arithmetic touches a Timestamp and the behaviour is the
same on every supported version.

This module imports plotly and nothing else -- no streamlit -- so it can be tested directly.
"""
from __future__ import annotations

import pandas as pd


def _iso(when) -> str:
    """The x position as an ISO-8601 string. Never a Timestamp, never a raw epoch int."""
    ts = pd.Timestamp(when)
    if ts is pd.NaT or pd.isna(ts):
        raise ValueError("cannot draw a vertical line at a null timestamp")
    return ts.isoformat()


def add_timestamp_vline(fig, when, *, label: str = "", colour: str = "#8E1B1B",
                        dash: str = "dash", width: float = 1.6, opacity: float = 0.9):
    """Draw a full-height vertical line at `when`, with an optional label above the plot.

    Equivalent to `add_vline(..., annotation_text=label)` but version-safe. The line is a
    shape spanning the paper height, so it does not depend on the y range, and the label is a
    separate annotation placed just above the plotting area.

    Returns the figure, so it can be chained.
    """
    x = _iso(when)
    fig.add_shape(type="line", xref="x", yref="paper", x0=x, x1=x, y0=0, y1=1,
                  line=dict(color=colour, width=width, dash=dash), opacity=opacity,
                  layer="below")
    if label:
        fig.add_annotation(xref="x", yref="paper", x=x, y=1.02, text=label,
                           showarrow=False, font=dict(color=colour, size=11),
                           xanchor="center", yanchor="bottom")
    return fig
