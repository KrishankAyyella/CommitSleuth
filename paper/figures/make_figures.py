#!/usr/bin/env python3
"""
Publication figures for the LinuxFLBench diagnosis paper.

Emits vector PDFs sized for a two-column IEEE/ACM layout (column width 3.33in,
full width 7.0in). Typography is matched to the document body: serif family,
9pt tick labels, 9pt axis labels, no chart titles (captions carry the title).

All values are frozen and taken from RESULTS.md. This script computes nothing.

Run:  python3 make_figures.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# ----------------------------------------------------------------- style
COL_W = 3.33      # single column (in)
FULL_W = 7.00     # full width (in)

DARK = "#1a1a1a"
MID = "#7a7a7a"
LIGHT = "#c8c8c8"
HATCH_EDGE = "#1a1a1a"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9,
    "axes.labelsize": 9,
    "axes.titlesize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.edgecolor": DARK,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "figure.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,     # embed TrueType, avoids Type-3 warnings at submission
    "ps.fonttype": 42,
})


def tidy(ax, ygrid=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if ygrid:
        ax.yaxis.grid(True, color=LIGHT, linewidth=0.5, zorder=0)
        ax.set_axisbelow(True)
    ax.tick_params(length=2.5)


def label_bars(ax, bars, fmt="{:.1f}", dy=1.2, size=7.5):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + dy, fmt.format(h),
                ha="center", va="bottom", fontsize=size, color=DARK)


# ============================================================ Figure 1
# Leakage: leaked vs clean across recall depths.
def fig_leakage():
    fig, ax = plt.subplots(figsize=(COL_W, 2.05))
    metrics = ["R@1", "R@5", "R@10"]
    leaked = [89.0, 91.2, 91.9]
    clean = [35.1, 51.0, 53.6]
    x = np.arange(len(metrics))
    w = 0.36

    b1 = ax.bar(x - w / 2, leaked, w, label="Leaked reports",
                facecolor="white", edgecolor=HATCH_EDGE, hatch="////", linewidth=0.7, zorder=3)
    b2 = ax.bar(x + w / 2, clean, w, label="Clean reports",
                facecolor=DARK, edgecolor=DARK, linewidth=0.7, zorder=3)
    label_bars(ax, b1); label_bars(ax, b2)

    ax.set_xticks(x); ax.set_xticklabels(metrics)
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 118)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.22),
              ncol=2, handlelength=1.4, borderpad=0.2, columnspacing=1.2)
    tidy(ax)
    fig.savefig("fig_leakage.pdf")
    plt.close(fig)


# ============================================================ Figure 2
# Lexical reachability gradient + share of bugs per band.
def fig_reachability():
    fig, ax = plt.subplots(figsize=(COL_W, 2.05))
    bands = ["top 10", "11–1000", ">1000"]
    acc = [42.9, 21.4, 12.5]
    share = [17.9, 47.9, 34.2]
    x = np.arange(len(bands))

    bars = ax.bar(x, acc, 0.5, facecolor=DARK, edgecolor=DARK, linewidth=0.7, zorder=3)
    label_bars(ax, bars, dy=1.0)
    ax.set_xticks(x); ax.set_xticklabels(bands)
    ax.set_xlabel("Lexical rank of the true file")
    ax.set_ylabel("SWE-Agent R@1 (%)")
    ax.set_ylim(0, 52)
    tidy(ax)

    ax2 = ax.twinx()
    ax2.plot(x, share, marker="o", markersize=3.2, linewidth=0.9,
             color=MID, linestyle="--", zorder=4)
    ax2.set_ylabel("Share of bugs (%)", color=MID)
    ax2.tick_params(axis="y", colors=MID, length=2.5)
    ax2.set_ylim(0, 62)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color(MID)
    for xi, s in zip(x, share):
        off = -4.6 if xi == 0 else 2.6
        ax2.text(xi + 0.10, s + off, f"{s:.1f}", fontsize=7, color=MID)

    fig.savefig("fig_reachability.pdf")
    plt.close(fig)


# ============================================================ Figure 3
# Dissociation: agent picks vs the lexical ranking that predicts their success.
def fig_dissociation():
    fig, ax = plt.subplots(figsize=(COL_W, 1.95))
    systems = ["SWE-Agent", "Agentless", "AutoCodeRover"]
    in_top10 = [36.2, 34.8, 24.8]
    median_rank = [46, 52, 111]
    y = np.arange(len(systems))[::-1]

    bars = ax.barh(y, in_top10, 0.45, facecolor=DARK, edgecolor=DARK, linewidth=0.7, zorder=3)
    for yi, v, m in zip(y, in_top10, median_rank):
        ax.text(v + 1.2, yi, f"{v:.1f}%  (median rank {m})",
                va="center", fontsize=7.5, color=DARK)

    ax.set_yticks(y); ax.set_yticklabels(systems)
    ax.set_xlabel("Selections falling in the lexical top 10 (%)")
    ax.set_xlim(0, 68)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.grid(True, color=LIGHT, linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5)
    fig.savefig("fig_dissociation.pdf")
    plt.close(fig)


# ============================================================ Figure 4
# Cascade fusion, before/after, with CI whiskers on the delta.
def fig_fusion():
    fig, ax = plt.subplots(figsize=(FULL_W * 0.62, 2.25))
    systems = ["SWE-Agent", "Agentless", "AutoCodeRover", "SWE-Agent\n+ LinuxFL+"]
    before = [47.0, 39.3, 35.9, 70.9]
    after = [58.1, 49.6, 51.3, 73.5]
    # asymmetric CI half-widths on the delta, drawn on the 'after' bar
    lo = [6.0, 5.1, 9.4, 0.0]
    hi = [17.1, 16.2, 22.2, 6.0]
    delta = [11.1, 10.3, 15.4, 2.6]

    x = np.arange(len(systems))
    w = 0.36
    b1 = ax.bar(x - w / 2, before, w, label="Agent alone",
                facecolor="white", edgecolor=HATCH_EDGE, hatch="\\\\\\\\", linewidth=0.7, zorder=3)
    b2 = ax.bar(x + w / 2, after, w, label="+ historical prior (cascade)",
                facecolor=DARK, edgecolor=DARK, linewidth=0.7, zorder=3)

    err_lo = [d - l for d, l in zip(delta, lo)]
    err_hi = [h - d for d, h in zip(delta, hi)]
    ax.errorbar(x + w / 2, after, yerr=[err_lo, err_hi], fmt="none",
                ecolor=MID, elinewidth=0.8, capsize=2.2, capthick=0.8, zorder=5)

    for xi, a, d, l in zip(x, after, delta, lo):
        tag = f"+{d:.1f}" + ("*" if l > 0 else "")
        ax.text(xi + w / 2, a + 7.0, tag, ha="center", fontsize=7.5, color=DARK)

    ax.set_xticks(x); ax.set_xticklabels(systems)
    ax.set_ylabel("R@10 (%)")
    ax.set_ylim(0, 92)
    ax.legend(frameon=False, loc="upper left", handlelength=1.4, borderpad=0.2)
    tidy(ax)
    fig.savefig("fig_fusion.pdf")
    plt.close(fig)


# ============================================================ Figure 5
# Complementarity: where each signal retrieves, by reachability band.
def fig_complementarity():
    fig, ax = plt.subplots(figsize=(COL_W, 2.0))
    bands = ["top 10\n(n=18)", "11–1000\n(n=56)", ">1000\n(n=43)"]
    lex = [100.0, 0.0, 0.0]
    hist = [50.0, 32.1, 11.6]
    x = np.arange(len(bands))
    w = 0.36

    b1 = ax.bar(x - w / 2, lex, w, label="Lexical",
                facecolor="white", edgecolor=HATCH_EDGE, hatch="////", linewidth=0.7, zorder=3)
    b2 = ax.bar(x + w / 2, hist, w, label="Historical prior",
                facecolor=DARK, edgecolor=DARK, linewidth=0.7, zorder=3)
    label_bars(ax, b1, dy=1.5); label_bars(ax, b2, dy=1.5)

    ax.set_xticks(x); ax.set_xticklabels(bands)
    ax.set_xlabel("Lexical reachability band")
    ax.set_ylabel("R@10 (%)")
    ax.set_ylim(0, 128)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.20),
              ncol=2, handlelength=1.4, borderpad=0.2, columnspacing=1.2)
    tidy(ax)
    fig.savefig("fig_complementarity.pdf")
    plt.close(fig)


# ============================================================ Figure 6
# Temporal split protocol for hyperparameter selection.
def fig_temporal_split():
    fig, ax = plt.subplots(figsize=(COL_W, 1.35))

    ax.add_patch(plt.Rectangle((0.0, 0.42), 0.60, 0.30, facecolor=LIGHT,
                               edgecolor=DARK, linewidth=0.7))
    ax.add_patch(plt.Rectangle((0.60, 0.42), 0.40, 0.30, facecolor=DARK,
                               edgecolor=DARK, linewidth=0.7))
    ax.text(0.30, 0.57, "tune  (n=70)", ha="center", va="center", fontsize=8, color=DARK)
    ax.text(0.80, 0.57, "held out  (n=47)", ha="center", va="center", fontsize=8, color="white")

    ax.annotate("", xy=(1.0, 0.28), xytext=(0.0, 0.28),
                arrowprops=dict(arrowstyle="->", linewidth=0.7, color=DARK))
    ax.text(0.0, 0.14, "earlier reports", fontsize=7.5, color=MID, ha="left")
    ax.text(1.0, 0.14, "later reports", fontsize=7.5, color=MID, ha="right")
    ax.plot([0.60, 0.60], [0.24, 0.42], color=DARK, linewidth=0.7)
    ax.text(0.60, 0.86, "split by report date", fontsize=7.5, color=DARK, ha="center")

    ax.set_xlim(-0.02, 1.02); ax.set_ylim(0.05, 1.0)
    ax.axis("off")
    fig.savefig("fig_temporal_split.pdf")
    plt.close(fig)


if __name__ == "__main__":
    fig_leakage()
    fig_reachability()
    fig_dissociation()
    fig_fusion()
    fig_complementarity()
    fig_temporal_split()
    print("figures written")
