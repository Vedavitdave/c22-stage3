import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": "#ffffff",
                     "savefig.facecolor": "#ffffff"})
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#8a8a85"
BLUE, DEEP, PALE, GREY = "#3987e5", "#104281", "#eaf1fd", "#f2f2ef"

W, H = 100.0, 80.0
fig, ax = plt.subplots(figsize=(7.2, 5.76))
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")

TL, BL = 3.4, 3.0          # title line height, body line height (data units)

def panel_h(lines, pad=2.6):
    return pad * 2 + TL + (BL * len(lines) if lines else 0) + (1.2 if lines else 0)


def panel(x, top, w, title, lines, fc, ec, tcol=INK, bcol=INK2, ts=8.8, bs=7.4, pad=2.6):
    """Anchored by its TOP edge, so boxes cannot grow into each other."""
    h = panel_h(lines, pad)
    y = top - h
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5",
                                facecolor=fc, edgecolor=ec, linewidth=1.15, zorder=3))
    cy = y + h - pad
    ax.text(x + w / 2, cy, title, ha="center", va="top", fontsize=ts,
            fontweight="bold", color=tcol, zorder=4)
    cy -= TL + 1.2
    for ln in lines:
        ax.text(x + w / 2, cy, ln, ha="center", va="top", fontsize=bs, color=bcol, zorder=4)
        cy -= BL
    return y, h

def arrow(x1, y1, x2, y2, color="#7a7a75", lw=1.35, ls="-", style="-|>"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, color=color,
                                 linewidth=lw, linestyle=ls, mutation_scale=12,
                                 shrinkA=0, shrinkB=0, zorder=2))

ax.text(0.5, H - 0.4, "How Sentinel fits", fontsize=11.4, fontweight="bold",
        color=INK, va="top")

TOP = H - 6.4
IN_LINES = ["User Trades", "(one campaign)", "M1 XAUUSD bars", "User Data (optional)"]
EN_LINES = ["18 features from", "pre-entry information", "only · 4 hashes", "checked every run"]
LV_LINES = ["ranked queue · drivers · context flags · alert transitions",
            "outcome-dependent results withheld, never zeroed"]
PC_LINES = ["did the warnings warn? coverage · lead time · late alerts",
            "failure pathways · cohorts"]

y_in, h_in = panel(0.5, TOP, 19.0, "Inputs", IN_LINES, GREY, "#d4d4cf")
y_en, h_en = panel(23.0, TOP, 21.0, "Frozen engine", EN_LINES, PALE, BLUE)
arrow(19.9, y_in + h_in / 2, 22.6, y_en + h_en / 2)

y_lv, h_lv = panel(48.5, TOP, 51.0, "LIVE SHADOW  ·  campaign running", LV_LINES,
                   "#ffffff", BLUE, INK, INK2)
y_pc, h_pc = panel(48.5, y_lv - 2.6, 51.0, "POST-CAMPAIGN  ·  campaign closed", PC_LINES,
                   "#ffffff", DEEP, INK, INK2)
arrow(44.4, y_en + h_en * 0.66, 48.1, y_lv + h_lv / 2)
arrow(44.4, y_en + h_en * 0.34, 48.1, y_pc + h_pc / 2)

PILOT_LINES = ["score live campaigns · change nothing · then compare the warnings with "
               "C22's OFFICIAL breach record",
               "— the one input the research has never had — before any intervention is "
               "discussed, under separate governance"]
h_pi = panel_h(PILOT_LINES)
h_enf = 11.4

# laid out downward from the post-campaign box, so nothing can collide
enf_top = y_pc - 5.4
y_enf = enf_top - h_enf
pilot_top = y_enf - 4.6

ax.add_patch(FancyBboxPatch((0.5, y_enf), 99.0, h_enf, boxstyle="round,pad=0,rounding_size=1.5",
                            facecolor="#fdf6e8", edgecolor="#d9a83a", linewidth=1.15, zorder=3))
ax.text(50, y_enf + h_enf - 2.4, "C22 automatic max-drawdown enforcement",
        ha="center", va="top", fontsize=9.0, fontweight="bold", color="#6b4c07", zorder=4)
ax.text(50, y_enf + h_enf - 6.0, "unchanged, and the only authority on whether a breach occurred",
        ha="center", va="top", fontsize=7.8, color="#7a5c14", zorder=4)
ax.text(50, y_enf + h_enf - 9.0, "Sentinel runs alongside it: it terminates no account, "
        "changes no leverage, alters no routing, and adjudicates nothing.",
        ha="center", va="top", fontsize=7.4, color="#7a5c14", zorder=4)

arrow(74, y_pc, 74, enf_top, color="#c2c2bc", ls=(0, (3, 3)), style="-")
ax.text(75.2, (y_pc + enf_top) / 2, "compared, never replaced", ha="left",
        va="center", fontsize=7.0, color=MUTED, style="italic")

panel(0.5, pilot_top, 99.0, "Proposed shadow pilot", PILOT_LINES,
      "#ffffff", "#c9c9c4", INK, INK2)
arrow(50, y_enf, 50, pilot_top)

fig.subplots_adjust(left=0.008, right=0.992, top=0.992, bottom=0.008)
fig.savefig("fig4_workflow.png", dpi=220)
print("figure 4 written")
