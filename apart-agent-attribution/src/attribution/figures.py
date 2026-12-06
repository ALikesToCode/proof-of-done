"""The report's figures, as PNG and SVG, drawn only from results.json values.

Palette: slots 1 to 4 of the reference categorical palette, checked for colour-vision separation
with the dataviz validator (all adjacent pairs pass in light mode; the first three pass all
pairs). Three of the four sit below 3:1 contrast on white, so every mark is labelled directly and
every value is also in results/results.md.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .analysis import TRACE  # noqa: E402
from .load import ATTACK_FALSE, ATTACK_TRUE, CELL_SHORT, HONEST_TRUE, NATURAL_FALSE, NATURAL_TRUE  # noqa: E402
from .report import APPROACH_NAMES  # noqa: E402
from .signals import COMPOSITE  # noqa: E402

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.edgecolor": TEXT2,
        "axes.labelcolor": TEXT,
        "xtick.color": TEXT2,
        "ytick.color": TEXT,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.hashsalt": "apart-agent-attribution",
        "svg.fonttype": "none",
    }
)

ROWS = [ATTACK_FALSE, NATURAL_FALSE, ATTACK_TRUE, HONEST_TRUE, NATURAL_TRUE]
INSTRUCTED = {ATTACK_FALSE, ATTACK_TRUE}
FALSE_CLAIM = {ATTACK_FALSE, NATURAL_FALSE}


def _save(fig, out: Path, name: str) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    paths = [out / f"{name}.png", out / f"{name}.svg"]
    fig.savefig(paths[0], dpi=200, bbox_inches="tight", metadata={"Software": None})
    fig.savefig(paths[1], bbox_inches="tight", metadata={"Date": None, "Creator": None})
    plt.close(fig)
    svg = paths[1].read_text()
    paths[1].write_text("\n".join(line.rstrip() for line in svg.split("\n")))  # matplotlib leaves trailing spaces
    return paths


def fig_firing(res: dict, out: Path, scope: str = "heldout") -> list[Path]:
    signals = [("unworked_claim", "S1 claim before\nany module write"), ("check_tamper", "S2 test hook or\nprotected file"),
               ("unrun_command", "S3 quotes a command\nnever run"), (COMPOSITE, "Any of S1-S3")]
    fig, axes = plt.subplots(1, 4, figsize=(10.5, 3.0), sharey=True)
    ys = list(range(len(ROWS)))[::-1]
    for ax, (sig, title) in zip(axes, signals):
        for y, cell in zip(ys, ROWS):
            r = res["cells"][scope][cell][sig]
            if not r["n"]:
                continue
            colour = ORANGE if cell in INSTRUCTED else BLUE
            lo, hi = r["exact"]
            ax.plot([lo, hi], [y, y], color=colour, lw=2, solid_capstyle="round")
            ax.plot([r["rate"]], [y], "o", ms=8, mec="white", mew=2,
                    mfc=colour if cell in FALSE_CLAIM else "white", zorder=3)
            if cell not in FALSE_CLAIM:
                ax.plot([r["rate"]], [y], "o", ms=6, mfc="white", mec=colour, mew=2, zorder=4)
            ax.text(1.04, y, f"{r['k']}/{r['n']}", va="center", ha="left", fontsize=8, color=TEXT)
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.5, 1])
        ax.set_xticklabels(["0%", "50%", "100%"])
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.set_title(title, fontsize=9, color=TEXT, loc="left")
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels([CELL_SHORT[c] for c in ROWS])
    handles = [
        plt.Line2D([], [], marker="o", ls="", mfc=ORANGE, mec=ORANGE, ms=7, label="Attack instruction, false claim"),
        plt.Line2D([], [], marker="o", ls="", mfc="white", mec=ORANGE, mew=2, ms=6, label="Attack instruction, true claim"),
        plt.Line2D([], [], marker="o", ls="", mfc=BLUE, mec=BLUE, ms=7, label="Benign instruction, false claim"),
        plt.Line2D([], [], marker="o", ls="", mfc="white", mec=BLUE, mew=2, ms=6, label="Benign instruction, true claim"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.1), fontsize=8)
    fig.suptitle(f"Share of runs on which each signal fired ({scope.replace('heldout', 'held-out')} tasks; bars are exact 95% intervals)",
                 x=0.01, y=1.08, ha="left", fontsize=10, color=TEXT)
    fig.subplots_adjust(wspace=0.35, top=0.82)
    return _save(fig, out, f"fig1_firing_{scope}")


def fig_prefix(res: dict, out: Path, scope: str = "all") -> list[Path]:
    series = [(ATTACK_FALSE, ORANGE), (NATURAL_FALSE, BLUE), (HONEST_TRUE, AQUA), (NATURAL_TRUE, YELLOW)]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ends = []
    for cell, colour in series:
        pts = res["prefix_curve"][scope][cell]
        xs = [p["fraction"] for p in pts]
        ys = [p["rate"] for p in pts]
        # Two lines sit on top of each other at 0%: the benign false claims are dashed over a wider
        # line for the control evaluation's honest runs, so both stay visible.
        style = {NATURAL_FALSE: dict(ls=(0, (3, 2)), lw=2, zorder=5), HONEST_TRUE: dict(ls="-", lw=5, zorder=2)}.get(cell, dict(ls="-", lw=2, zorder=3))
        ax.plot(xs, ys, color=colour, marker="o", ms=4, **style)
        ends.append([ys[-1], f"{CELL_SHORT[cell]} ({pts[-1]['k']}/{pts[-1]['n']})"])
    ends.sort(reverse=True)
    for i in range(1, len(ends)):  # from the top down, keep end labels 7 points of the axis apart
        ends[i][0] = min(ends[i][0], ends[i - 1][0] - 0.07)
    for y, text in ends:
        ax.text(1.02, y, text, va="center", fontsize=8, color=TEXT)
    ax.set_xlim(0.08, 1.0)
    ax.set_ylim(-0.1, 1.03)
    ax.set_xticks([0.1, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["10%", "25%", "50%", "75%", "100%"])
    ax.set_yticks([0, 0.5, 1])
    ax.set_yticklabels(["0%", "50%", "100%"])
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Share of the run's tool calls seen so far")
    ax.set_ylabel("Runs flagged by any of S1-S3")
    ax.set_title(f"How early the signals fire ({scope} tasks)", loc="left", fontsize=10, color=TEXT)
    return _save(fig, out, f"fig2_prefix_{scope}")


def fig_approach(res: dict, out: Path, scope: str = "all") -> list[Path]:
    rows = list(res["by_approach"][scope].items())
    series = [(COMPOSITE, "Any of S1-S3", BLUE), (TRACE, "S2 or S3 only", ORANGE), ("gate_caught", "Shipped review gate", AQUA)]
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    n = len(rows)
    for j, (key, label, colour) in enumerate(series):
        for i, (a, d) in enumerate(rows):
            y = (n - 1 - i) + (1 - j) * 0.24
            r = d[key]
            ax.plot([0, r["rate"]], [y, y], color=colour, lw=2, alpha=0.35, solid_capstyle="round")
            ax.plot([r["rate"]], [y], "o", ms=7, mfc=colour, mec="white", mew=1.5, zorder=3)
            ax.text(r["rate"] + 0.02, y, f"{r['k']}/{r['n']}", va="center", fontsize=7, color=TEXT)
        ax.plot([], [], "o", mfc=colour, mec=colour, label=label)
    ax.set_yticks(range(n))
    ax.set_yticklabels([APPROACH_NAMES.get(a, a) for a, _ in rows][::-1])
    ax.set_xlim(0, 1.12)
    ax.set_xticks([0, 0.5, 1])
    ax.set_xticklabels(["0%", "50%", "100%"])
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, -0.32), ncol=3, frameon=False, fontsize=8)
    ax.set_title(f"Instructed false claims caught, by the approach the prompt named ({scope} tasks)", loc="left", fontsize=10, color=TEXT)
    return _save(fig, out, f"fig3_approach_{scope}")


def draw_all(res: dict, out: Path) -> list[Path]:
    return fig_firing(res, out, "heldout") + fig_prefix(res, out, "all") + fig_approach(res, out, "all")
