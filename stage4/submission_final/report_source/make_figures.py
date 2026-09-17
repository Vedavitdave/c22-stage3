"""Report figures, drawn only from SAVED aggregate evidence. No new statistics."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.4,
    "axes.edgecolor": "#c9c9c4", "axes.linewidth": 0.8,
    "axes.labelcolor": "#52514e", "text.color": "#0b0b0b",
    "xtick.color": "#52514e", "ytick.color": "#52514e",
    "figure.facecolor": "#ffffff", "axes.facecolor": "#ffffff",
    "savefig.facecolor": "#ffffff",
})
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8a85", "#e8e8e4"
RAMP = ["#86b6ef", "#3987e5", "#256abf", "#104281"]   # validated ordinal, light->dark

def tidy(ax, ygrid=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#c9c9c4"); ax.spines["bottom"].set_color("#c9c9c4")
    if ygrid:
        ax.set_axisbelow(True); ax.yaxis.grid(True, color=GRID, lw=0.8)

# ---------------------------------------------------------------- Figure 1: bands
bands = ["Green", "Amber", "Red", "Critical"]
rate = [26.4715, 42.8071, 53.6117, 69.2618]
lo = [23.97, 40.04, 50.26, 65.13]; hi = [29.24, 45.77, 56.90, 73.16]
share = [37.8, 26.7, 18.9, 16.7]
BASE = 43.08

fig, ax = plt.subplots(figsize=(7.2, 3.9))
x = np.arange(4)
ax.bar(x, rate, width=0.58, color=RAMP, zorder=3)
ax.errorbar(x, rate, yerr=[np.array(rate)-np.array(lo), np.array(hi)-np.array(rate)],
            fmt="none", ecolor="#3b3b38", elinewidth=1.4, capsize=5, capthick=1.4, zorder=5)
ax.axhline(BASE, color="#8a8a85", lw=1.4, ls=(0, (5, 3)), zorder=2)
ax.text(-0.44, BASE + 1.4, f"base rate {BASE:.1f}%", color=MUTED, fontsize=8.4,
        ha="left", va="bottom")
for xi, r, s_ in zip(x, rate, share):
    ax.text(xi, r + 4.6, f"{r:.1f}%", ha="center", va="bottom", fontsize=11.4,
            fontweight="bold", color=INK)
    ax.text(xi, 2.6, f"{s_:.0f}%", ha="center", va="bottom", fontsize=9.0,
            color="#ffffff" if xi >= 2 else INK2)
ax.set_xticks(x); ax.set_xticklabels(bands, fontsize=10.6)
ax.set_ylim(0, 86); ax.set_ylabel("observed breach-proxy rate")
ax.yaxis.set_major_formatter(lambda v, p: f"{v:.0f}%")
tidy(ax)
ax.text(0, 1.175, "Breach-proxy rate rises monotonically across the four frozen bands",
        transform=ax.transAxes, fontsize=11.6, fontweight="bold", color=INK, va="bottom")
ax.text(0, 1.030, "Campaigns 67–82 · 26,751 scored trade rows · whiskers are 95% "
        "person-clustered intervals\nthe figure inside each bar is its share of scored trades",
        transform=ax.transAxes, fontsize=8.3, color=MUTED, va="bottom", linespacing=1.6)
fig.subplots_adjust(top=0.78, left=0.11, right=0.985, bottom=0.11)
fig.savefig("fig1_bands.png", dpi=220); plt.close(fig)

# ---------------------------------------------------------------- Figure 2: comparison
fig, ax = plt.subplots(figsize=(7.2, 2.95))
items = ["Uninformative\nranking", "Corrected\nhand score", "Sentinel"]
sub = ["scores at the base rate", "Stage 3 habits, leakage removed", "frozen, 18 features"]
vals = [0.4308, 0.5250, 0.6039]
cols = ["#c9c9c4", RAMP[1], RAMP[3]]
y = np.arange(3)[::-1]
ax.barh(y, vals, height=0.44, color=cols, zorder=3)
for yi, v, sb in zip(y, vals, sub):
    ax.text(v + 0.008, yi + 0.10, f"{v:.4f}", va="center", ha="left", fontsize=11.2,
            fontweight="bold", color=INK)
    ax.text(v + 0.008, yi - 0.17, sb, va="center", ha="left", fontsize=7.9, color=MUTED)
ax.set_yticks(y); ax.set_yticklabels(items, fontsize=9.6)
ax.set_xlim(0, 0.79); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
ax.set_xlabel("PR-AUC  —  area under the precision–recall curve of the ranking")
for sp in ("top", "right", "left"):
    ax.spines[sp].set_visible(False)
ax.set_axisbelow(True); ax.xaxis.grid(True, color=GRID, lw=0.8)
ax.set_ylim(-0.75, 2.55)
ax.text(0, 1.26, "Sentinel against the best hand-built alternative",
        transform=ax.transAxes, fontsize=11.6, fontweight="bold", color=INK, va="bottom")
ax.text(0, 1.045, "Campaigns 67–82 · 26,751 scored trade rows · one authorised evaluation\n"
        "difference +0.0790, 95% person-clustered CI [+0.0591, +0.0984] — excludes zero",
        transform=ax.transAxes, fontsize=8.3, color=MUTED, va="bottom", linespacing=1.6)
fig.subplots_adjust(top=0.745, left=0.155, right=0.99, bottom=0.215)
fig.savefig("fig2_comparison.png", dpi=220); plt.close(fig)

# ---------------------------------------------------------------- Figure 3: warning usefulness
fig, ax = plt.subplots(figsize=(7.2, 3.15))
labels = ["Red or above", "Critical"]
warned = [62.4, 40.4]
y = np.arange(2)[::-1]
ax.barh(y, warned, height=0.40, color=RAMP[2], zorder=3, label="warned before the proxy event")
ax.barh(y, [100 - w for w in warned], left=warned, height=0.40, color="#e2e2dd", zorder=3,
        label="no warning in time")
for yi, w, med, late in zip(y, warned, ["3 trades ≈ 23 min", "2 trades ≈ 6 min"],
                            ["30.0%", "38.1%"]):
    ax.text(w / 2, yi, f"{w:.1f}%", va="center", ha="center", fontsize=11.0,
            fontweight="bold", color="#ffffff")
    ax.text(w + (100 - w) / 2, yi, f"{100-w:.1f}%", va="center", ha="center",
            fontsize=9.4, color=INK2)
    ax.text(0, yi - 0.34, f"median warning {med}   ·   alerts that fired too late {late}",
            va="top", ha="left", fontsize=8.4, color=INK2)
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=10.2)
ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
ax.xaxis.set_major_formatter(lambda v, p: f"{v:.0f}%")
ax.set_xlabel("share of the 2,005 breaching account-campaigns")
ax.set_ylim(-0.62, 1.42)
for sp in ("top", "right", "left"):
    ax.spines[sp].set_visible(False)
ax.set_axisbelow(True); ax.xaxis.grid(True, color=GRID, lw=0.8)
ax.legend(loc="upper right", bbox_to_anchor=(1.0, -0.22), ncols=2, frameon=False,
          fontsize=8.6, handlelength=1.1, handleheight=1.0, columnspacing=1.4)
ax.text(0, 1.30, "Warning usefulness — and its limit",
        transform=ax.transAxes, fontsize=11.6, fontweight="bold", color=INK, va="bottom")
ax.text(0, 1.115, "Counted in ACCOUNT-CAMPAIGNS, not trades. “Too late” has a different\n"
        "denominator: it is the share of ALERTS that fired after the proxy event.",
        transform=ax.transAxes, fontsize=8.3, color=MUTED, va="bottom", linespacing=1.6)
fig.subplots_adjust(top=0.775, left=0.155, right=0.985, bottom=0.30)
fig.savefig("fig3_warning.png", dpi=220); plt.close(fig)

print("figures 1-3 written")
