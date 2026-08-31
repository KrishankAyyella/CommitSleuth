#!/usr/bin/env python3
"""
Graphical abstract for JSS submission.

JSS spec (Guide for Authors, item 6): image sized 531 x 1328 px (h x w) or
proportionally larger, readable at 5 x 13 cm, format TIFF/EPS/PDF/MS Office.
This script emits a vector PDF at exactly that aspect ratio (531:1328) so it
stays sharp at any print size, plus a 300-dpi PNG preview at 1328x531 px for
quick viewing without a PDF reader.

Run: python3 make_graphical_abstract.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

DARK = "#1a1a1a"
MID = "#6a6a6a"
ACCENT = "#eaeaea"
ACCENT2 = "#dcdcdc"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
})

# 531:1328 aspect ratio, held exactly; absolute size doesn't matter for a
# vector PDF, but bigger source coordinates make text sizing easier to tune.
W, H = 13.28, 5.31
fig, ax = plt.subplots(figsize=(W, H))
ax.set_xlim(0, 100)
ax.set_ylim(0, 40)
ax.axis("off")


def box(x, y, w, h, text, fill="white", fs=9.5, lw=1.0, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6",
                                 linewidth=lw, edgecolor=DARK, facecolor=fill))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
             fontsize=fs, color=DARK, linespacing=1.35, weight=weight)


def arrow(x1, y1, x2, y2, lw=1.1, color=DARK):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                  mutation_scale=14, linewidth=lw, color=color,
                                  shrinkA=2, shrinkB=2))


# --- row 1: the diagnosis (left to right) -----------------------------------
box(1, 24, 15, 11, "Bug report", fill=ACCENT, fs=10)
box(20, 24, 20, 11, "Text-match rank\nof true file\n(entry point, not\na ranking signal)", fs=9)
box(44, 24, 20, 11, "LLM agent's\nown top pick\n(median rank 52--229)", fs=9)
box(68, 24, 30, 11, "89.0% vs 35.1% accuracy:\nleaked vs.\\ clean reports\n(53.9-pt gap, all 16 systems)",
    fill=ACCENT2, fs=9)

arrow(16, 29.5, 20, 29.5)
arrow(40, 29.5, 44, 29.5)
arrow(64, 29.5, 68, 29.5)

# --- row 2: the fix ----------------------------------------------------------
box(1, 6, 22, 11, "874,211 kernel commits\n$\\rightarrow$ historical prior\n(temporally safe)", fill=ACCENT, fs=9)
box(27, 6, 24, 11, "Cascade fusion\nagent ranking kept verbatim;\nprior fills what's below it", fs=8.6)
box(55, 6, 43, 11,
    "+10.3 to +15.4 pts top-10 recall\non 3 of 4 systems\n(top-1 cannot fall, by construction)",
    fill=ACCENT2, fs=9.5, weight="bold")

arrow(23, 11.5, 27, 11.5)
arrow(51, 11.5, 55, 11.5)

# vertical link between the two rows
arrow(12, 24, 12, 17)
ax.text(13, 20.3, "the diagnosis\nmotivates the fix", fontsize=7.8, color=MID,
        ha="left", va="center", style="italic")

fig.tight_layout(pad=0.15)
fig.savefig("graphical_abstract.pdf", bbox_inches="tight", pad_inches=0.05)
fig.savefig("graphical_abstract.png", dpi=300, bbox_inches="tight", pad_inches=0.05)
plt.close(fig)
print("graphical abstract written: graphical_abstract.pdf, graphical_abstract.png")
