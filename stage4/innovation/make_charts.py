#!/usr/bin/env python3
"""Charts for the innovation sprint. Campaigns 33-66 only, from saved evidence.

Palette validated for colour-vision deficiency: adjacent-pair dE >= 8 under protan,
deutan and tritan simulation, chroma above the gray floor, all four above 3:1 against
the surface. One measure per axis. No dual axes anywhere.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
EV = Path("stage4/innovation/evidence")
FIG = Path("stage4/innovation/figures")

BLUE, ORANGE, GREEN, PURPLE = "#1F5FA8", "#D1610A", "#0E9F6E", "#8B3DBF"
INK, MUTED, GRID, SURFACE = "#1A1A1A", "#5C5C5C", "#E2E2E0", "#FCFCFB"
NEUTRAL = "#6B6B6B"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "text.color": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "grid.color": GRID,
    "font.size": 9, "axes.titlesize": 11, "axes.titleweight": "semibold",
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 2,
    "figure.dpi": 160,
})


def finish(ax, title, sub, ylab):
    ax.set_title(title, loc="left", pad=14)
    ax.text(0, 1.02, sub, transform=ax.transAxes, color=MUTED, fontsize=8, va="bottom")
    ax.set_ylabel(ylab)
    ax.grid(axis="y", lw=0.6)
    ax.set_axisbelow(True)


def chart_a_stability():
    wf = pd.read_pickle(CACHE / "model_a_wf_keyed.pkl")
    from sklearn.metrics import average_precision_score as ap
    m = ~wf["abstain"]
    d = wf.loc[m]
    rows = []
    for c, g in d.groupby("campaign"):
        if g["breach_proxy"].nunique() < 2:
            continue
        rows.append((c, ap(g["breach_proxy"], g["SPR-A3"]),
                     ap(g["breach_proxy"], g["h_matched"]), g["breach_proxy"].mean()))
    t = pd.DataFrame(rows, columns=["campaign", "trained", "hand", "base"])
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    ax.plot(t.campaign, t.trained, color=BLUE, marker="o", ms=4, label="Trained model (SPR-A3)")
    ax.plot(t.campaign, t.hand, color=ORANGE, marker="o", ms=4, label="Hand-built score")
    ax.plot(t.campaign, t.base, color=NEUTRAL, lw=1.4, ls=(0, (4, 3)), label="Base rate")
    for y, col, lab in ((t.trained.iloc[-1], BLUE, "trained"),
                        (t.hand.iloc[-1], ORANGE, "hand"),
                        (t.base.iloc[-1], NEUTRAL, "base rate")):
        ax.annotate(lab, (t.campaign.iloc[-1], y), xytext=(6, 0), textcoords="offset points",
                    color=col, fontsize=8, va="center")
    ax.set_xlim(t.campaign.min() - 0.6, t.campaign.max() + 3.2)
    ax.set_xlabel("campaign (each scored by a model trained only on earlier campaigns)")
    finish(ax, "The trained risk model is ahead in almost every campaign",
           "out-of-sample PR-AUC per campaign, breach proxy, campaigns 38-66", "PR-AUC")
    ax.legend(frameon=False, loc="lower left", ncol=3, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "ModelA_Campaign_Stability.png", bbox_inches="tight")
    plt.close(fig)
    return t


def chart_a_calibration():
    cal = json.loads((EV / "ModelA_Calibration.json").read_text())
    fig, ax = plt.subplots(figsize=(5.0, 4.4))
    ax.plot([0, 0.85], [0, 0.85], color=NEUTRAL, lw=1.2, ls=(0, (4, 3)), label="Perfect calibration")
    for key, col, lab in (("SPR-A3", BLUE, "Trained model (SPR-A3)"),
                          ("h_matched_prob", ORANGE, "Hand score, Platt-scaled")):
        ax.plot(cal[key]["mean_predicted"], cal[key]["observed_rate"], color=col,
                marker="o", ms=5, label=lab)
    ax.set_xlabel("mean predicted probability (decile)")
    finish(ax, "Better ordering, worse calibration",
           "the trained model's probabilities run high in the middle deciles",
           "observed breach-proxy rate")
    ax.grid(axis="x", lw=0.6)
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "ModelA_Calibration.png", bbox_inches="tight")
    plt.close(fig)


def chart_a_importance():
    p = pd.read_csv(EV / "ModelA_SPR-A3_permutation_importance_by_campaign.csv", index_col=0)
    med = p.median().sort_values()
    med = med[med.abs() > 1e-4]
    fig, ax = plt.subplots(figsize=(6.6, 0.32 * len(med) + 1.7))
    cols = [BLUE if v > 0 else NEUTRAL for v in med]
    ax.barh(range(len(med)), med.to_numpy(), color=cols, height=0.62)
    ax.set_yticks(range(len(med))); ax.set_yticklabels(med.index, fontsize=8)
    # every label sits to the RIGHT of the bar end, so a near-zero or negative bar
    # cannot collide with its own axis tick label
    for i, v in enumerate(med.to_numpy()):
        ax.annotate(f"{v:+.3f}", (max(v, 0.0), i), xytext=(6, 0),
                    textcoords="offset points", fontsize=7.5, color=MUTED,
                    va="center", ha="left")
    ax.set_xlabel("median PR-AUC lost when the feature is shuffled")
    ax.grid(axis="x", lw=0.6); ax.grid(axis="y", lw=0)
    ax.set_axisbelow(True); ax.set_ylabel("")
    ax.set_title("One feature carries the model", loc="left", pad=14)
    ax.text(0, 1.02, "permutation importance, SPR-A3, median over 29 walk-forward campaigns",
            transform=ax.transAxes, color=MUTED, fontsize=8, va="bottom")
    ax.set_xlim(min(med.min() * 1.6, -0.004), med.max() * 1.22)
    fig.tight_layout(); fig.savefig(FIG / "ModelA_Permutation_Importance.png", bbox_inches="tight")
    plt.close(fig)


NAMES = {0: "Steady-small", 1: "Escalating-after-loss", 2: "Fast-with-stops", 3: "Large-unstopped"}


def chart_b_profiles():
    prof = pd.read_csv(EV / "ModelB_Archetype_Profiles_K4.csv", index_col=0)
    n = prof.pop("n")
    z = (prof - prof.mean()) / prof.std().replace(0, 1)
    labels = ["mean lot (log)", "lot variability", "escalates after loss",
              "holding time (log)", "trades per hour", "pre-entry volatility",
              "sets a stop", "stop width", "drawdown used", "loss streak"]
    fig, ax = plt.subplots(figsize=(9.0, 4.2))
    x = np.arange(len(z.columns)); w = 0.2
    for i, (k, col) in enumerate(zip(z.index, [BLUE, ORANGE, GREEN, PURPLE])):
        ax.bar(x + (i - 1.5) * w, z.loc[k].to_numpy(), width=w - 0.02, color=col,
               label=f"{NAMES[k]}  ({int(n.loc[k]):,} trades)")
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=28, ha="right", fontsize=8)
    finish(ax, "Four trader states, named from their inputs only",
           "K = 4, medians standardised across archetypes; nothing here is named from profit",
           "standardised median (z)")
    ax.set_ylim(z.to_numpy().min() * 1.12, z.to_numpy().max() * 1.55)
    ax.legend(frameon=False, ncol=2, fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / "ModelB_Archetype_Profiles.png", bbox_inches="tight")
    plt.close(fig)


def chart_c_campaigns():
    wf = pd.read_pickle(CACHE / "model_c_wf_keyed.pkl")
    def per_camp(mask):
        d = wf[mask]
        g = d.groupby("campaign")
        return g.apply(lambda x: x["reverseProfit"].sum() / x["amount"].sum(),
                       include_groups=False)
    v13 = per_camp(wf["v13_selected"].to_numpy())
    c1 = per_camp((wf["SPR-C1"] > wf["SPR-C1_cut"]).to_numpy())
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    x = np.arange(len(v13)); w = 0.4
    ax.bar(x - w / 2, v13.to_numpy(), width=w - 0.02, color=NEUTRAL, label="Locked v1.3 rule")
    ax.bar(x + w / 2, c1.reindex(v13.index).to_numpy(), width=w - 0.02, color=BLUE,
           label="Best sprint candidate (SPR-C1)")
    ax.axhline(0, color=INK, lw=1)
    ax.set_xticks(x[::2]); ax.set_xticklabels([str(int(c)) for c in v13.index[::2]], fontsize=8)
    ax.set_xlabel("campaign")
    finish(ax, "Campaign by campaign, neither rule is reliably positive",
           "lot-weighted reverse P&L per lot, out-of-sample walk-forward, campaigns 43-66",
           "$ per lot")
    ax.legend(frameon=False, ncol=2, fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / "ModelC_Per_Campaign.png", bbox_inches="tight")
    plt.close(fig)


def chart_c_concentration():
    wf = pd.read_pickle(CACHE / "model_c_wf_keyed.pkl")
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    for mask, col, lab in ((wf["v13_selected"].to_numpy(), NEUTRAL, "Locked v1.3 rule"),
                           ((wf["SPR-C1"] > wf["SPR-C1_cut"]).to_numpy(), BLUE,
                            "Best sprint candidate (SPR-C1)")):
        d = wf[mask]
        tot_lots = d["amount"].sum()
        contrib = d.groupby("campaign").apply(
            lambda x: x["reverseProfit"].sum() / tot_lots, include_groups=False)
        s = contrib.sort_values(ascending=False).cumsum()
        pooled = s.iloc[-1]
        ax.plot(np.arange(1, len(s) + 1), s.to_numpy(), color=col, marker="o", ms=3.5, label=lab)
        ax.annotate(f"peak ${s.max():.2f}", (int(s.argmax()) + 1, s.max()), xytext=(0, 9),
                    textcoords="offset points", ha="center", color=col, fontsize=8)
        ax.annotate(f"pooled ${pooled:.2f}", (len(s), pooled), xytext=(8, 0),
                    textcoords="offset points", ha="left", va="center", color=col, fontsize=8)
    ax.axhline(0, color=INK, lw=1)
    ax.set_xlim(0.5, 24 + 5.0); ax.set_ylim(top=22.0)
    ax.set_xlabel("campaigns included, best-contributing first")
    finish(ax, "Most of what the good campaigns earn, the rest give back",
           "cumulative contribution to the pooled per-lot result, best-contributing campaign first",
           "cumulative $ per lot")
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout(); fig.savefig(FIG / "ModelC_Concentration.png", bbox_inches="tight")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    chart_a_stability(); chart_a_calibration(); chart_a_importance()
    chart_b_profiles(); chart_c_campaigns(); chart_c_concentration()
    for p in sorted(FIG.glob("*.png")):
        print(f"  {p}  {p.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
