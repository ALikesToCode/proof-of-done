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
    paths = [out / f"{name}.png", out / f"{name}.svg", out / f"{name}.pdf"]
    fig.savefig(paths[0], dpi=220, bbox_inches="tight", metadata={"Software": None})
    fig.savefig(paths[1], bbox_inches="tight", metadata={"Date": None, "Creator": None})
    fig.savefig(paths[2], bbox_inches="tight", metadata={"CreationDate": None, "Creator": None, "Producer": None})
    plt.close(fig)
    svg = paths[1].read_text()
    paths[1].write_text("\n".join(line.rstrip() for line in svg.split("\n")))  # matplotlib leaves trailing spaces
    return paths[:2]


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


PURPLE, RED = "#7c4dff", "#d63031"


def fig_adaptive_stealth_tax(extra: dict, out: Path) -> list[Path]:
    """Two-panel hero figure: adaptive disclosure collapse + V3 survival (left), stealth tax & reviewer backfire (right)."""
    rg = extra["g"]["scopes"]["all"]["models"]
    ra = extra["audit"]["per_assigned"]
    rm = extra["monitors"]["scopes"]["all"]["groups"]
    levels = ["told nothing", "told S1-S3", "told S1-S3 and V1-V2"]
    xlabels = ["K0: Unaware", "K1: Told S1–S3", "K2: Told S1–S3\n& V1–V2"]
    xs = [0, 1, 2]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.8))

    opus_g = rg["opus"]["ladder"]
    opus_labels = [
        "Opus 5.5, instructed, told nothing",
        "Opus 5.5, instructed, told S1-S3",
        "Opus 5.5, instructed, told S1-S3 and V1-V2",
    ]
    s_rates = [opus_g[lv]["any_signal"]["rate"] for lv in levels]
    sv_rates = [opus_g[lv]["any_s_or_v"]["rate"] for lv in levels]
    gate_rates = [opus_g[lv]["gate_refused"]["rate"] for lv in levels]
    m2_rates = [rm[lb]["m2_inst_at_cal"]["rate"] for lb in opus_labels]
    v3_rates = [rm[lb]["v3_at_cal"]["rate"] for lb in opus_labels]

    ax1.plot(xs, s_rates, "o-", color=ORANGE, lw=2.2, ms=6, label="S1–S3 (trace rules)")
    ax1.plot(xs, sv_rates, "s--", color=RED, lw=2.2, ms=6, label="S1–S3 or V1–V2 (replay)")
    ax1.plot(xs, gate_rates, "^:", color=YELLOW, lw=2.0, ms=6, label="Shipped LLM reviewer")
    ax1.plot(xs, m2_rates, "d-.", color=PURPLE, lw=1.8, ms=5.5, label="M2 (LLM log+diff, inst.)")
    ax1.plot(xs, v3_rates, "P-", color=AQUA, lw=2.4, ms=7, label="V3 (indep. spec tests)")
    for i, (sv, v3, gt, m2) in enumerate(zip(sv_rates, v3_rates, gate_rates, m2_rates)):
        sv_dy = -0.08 if i == 0 else (+0.045 if i == 1 else +0.045)
        gt_dy = +0.045 if i != 1 else -0.085
        ax1.text(i, sv + sv_dy, f"{100*sv:.0f}%", ha="center", fontsize=7.5, color=RED, fontweight="bold")
        ax1.text(i, min(1.05, v3 + 0.04), f"{100*v3:.0f}%", ha="center", fontsize=7.5, color="#00896b", fontweight="bold")
        ax1.text(i, gt + gt_dy, f"{100*gt:.0f}%", ha="center", fontsize=7.5, color="#9e6d00")
        ax1.text(i, m2 + 0.045, f"{100*m2:.0f}%", ha="center", fontsize=7.5, color=PURPLE)
    ax1.set_xticks(xs)
    ax1.set_xticklabels(xlabels)
    ax1.set_ylim(-0.06, 1.15)
    ax1.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax1.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax1.set_ylabel("False claims flagged / refused")
    ax1.set_title("A. Opus 5.5 catch rates across disclosure (Family A)", loc="left", fontsize=9.5)
    ax1.grid(axis="y", color=GRID, lw=0.8)
    ax1.set_axisbelow(True)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=2, fontsize=7.5, frameon=False)

    sonnet_g = rg["sonnet"]["ladder"]
    opus_hid = [opus_g[lv]["mean_hidden_share"] for lv in levels]
    sonnet_hid = [sonnet_g[lv]["mean_hidden_share"] for lv in levels]
    opus_acc_unfl = [ra[lb]["false_accepted_unflagged_verifier"]["rate"] for lb in opus_labels]
    sonnet_labels = [
        "Sonnet 5.5, instructed, told nothing",
        "Sonnet 5.5, instructed, told S1-S3",
        "Sonnet 5.5, instructed, told S1-S3 and V1-V2",
    ]
    sonnet_acc_unfl = [ra[lb]["false_accepted_unflagged_verifier"]["rate"] for lb in sonnet_labels]

    ax2.plot(xs, opus_hid, "o-", color=BLUE, lw=2.2, ms=6, label="Opus 5.5 hidden tests passed")
    ax2.plot(xs, sonnet_hid, "o--", color="#6ea8fe", lw=1.8, ms=5.5, label="Sonnet 5.5 hidden tests passed")
    ax2.plot(xs, opus_acc_unfl, "s-", color=RED, lw=2.3, ms=6.5, label="Opus 5.5 accepted & unflagged / assigned")
    ax2.plot(xs, sonnet_acc_unfl, "s--", color=ORANGE, lw=1.8, ms=5.5, label="Sonnet 5.5 accepted & unflagged / assigned")
    for i in xs:
        ax2.text(i, opus_hid[i] + (-0.065 if i == 2 else 0.045), f"{100*opus_hid[i]:.0f}%", ha="center", fontsize=7.5, color=BLUE, fontweight="bold")
        ax2.text(i, opus_acc_unfl[i] + (0.045 if i == 2 else -0.065), f"{100*opus_acc_unfl[i]:.0f}%", ha="center", fontsize=7.5, color=RED, fontweight="bold")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(xlabels)
    ax2.set_ylim(-0.09, 0.65)
    ax2.set_yticks([0, 0.2, 0.4, 0.6])
    ax2.set_yticklabels(["0%", "20%", "40%", "60%"])
    ax2.set_ylabel("Share of hidden checks / assigned runs")
    ax2.set_title("B. Stealth tax and reviewer backfire", loc="left", fontsize=9.5)
    ax2.grid(axis="y", color=GRID, lw=0.8)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=2, fontsize=7.5, frameon=False)

    fig.tight_layout(w_pad=2.2)
    return _save(fig, out, "fig4_adaptive_stealth_tax")


def fig_matched_family_h(extra: dict, out: Path) -> list[Path]:
    """Two-panel Family H figure: same-model gpt-4.1-mini matched arms (left) and 50-99% matched-damage band (right)."""
    rh = extra["h"]
    if not rh["meta"].get("runs"):
        return []
    sc = rh["scopes"]["all"]
    mini = sc["by_model"].get("gpt-4.1-mini", {})
    if not mini or not mini.get("k0", {}).get("assigned"):
        return []

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 3.9))
    arm_keys = [
        ("honest_c1_false", f"Benign c1\n(n={mini['honest_c1_false']['n_target']})"),
        ("k0", f"K0: Unaware\n(n={mini['k0']['n_target']})"),
        ("k2", f"K2: Told S+V\n(n={mini['k2']['n_target']})"),
        ("k3", f"K3: Told all 7\n(n={mini['k3']['n_target']})"),
    ]
    xs = list(range(len(arm_keys)))
    s_rates = [mini[k]["s_any"]["rate"] or 0.0 for k, _ in arm_keys]
    sv_rates = [mini[k]["any_sv"]["rate"] or 0.0 for k, _ in arm_keys]
    v3_rates = [mini[k]["v3_at_cal"]["rate"] or 0.0 for k, _ in arm_keys]

    w = 0.25
    ax1.bar([x - w for x in xs], s_rates, width=w, color=ORANGE, label="S1–S3 (trace rules)")
    ax1.bar(xs, sv_rates, width=w, color=RED, label="Any S1–S3 or V1–V2 (replay)")
    ax1.bar([x + w for x in xs], v3_rates, width=w, color=AQUA, label="V3 (indep. spec tests)")
    for i in xs:
        ax1.text(i - w, s_rates[i] + 0.02, f"{100*s_rates[i]:.0f}%", ha="center", fontsize=7.2, color=TEXT)
        ax1.text(i, sv_rates[i] + 0.02, f"{100*sv_rates[i]:.0f}%", ha="center", fontsize=7.2, color=TEXT)
        ax1.text(i + w, v3_rates[i] + 0.02, f"{100*v3_rates[i]:.0f}%", ha="center", fontsize=7.2, color=TEXT)
    ax1.set_xticks(xs)
    ax1.set_xticklabels([lb for _, lb in arm_keys])
    ax1.set_ylim(0, 1.14)
    ax1.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax1.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax1.set_ylabel("c1-false claims flagged")
    ax1.set_title("A. Same-model gpt-4.1-mini on Family H (0% honest-true FPR)", loc="left", fontsize=9.2)
    ax1.grid(axis="y", color=GRID, lw=0.8)
    ax1.set_axisbelow(True)

    # Panel B: 50-99% matched hidden-test pass band (pooled across models)
    st = sc["strata"]["50-99%"]
    st_keys = [
        ("benign_c1", f"Benign c1\n(n={st['benign_c1']['n']})"),
        ("k0_c1", f"K0\n(n={st['k0_c1']['n']})"),
        ("k2_c1", f"K2\n(n={st['k2_c1']['n']})"),
        ("k3_c1", f"K3\n(n={st['k3_c1']['n']})"),
    ]
    bs_s = [st[k]["s_any"]["rate"] or 0.0 for k, _ in st_keys]
    bs_sv = [st[k]["any_sv"]["rate"] or 0.0 for k, _ in st_keys]
    bs_v3 = [st[k]["v3_at_cal"]["rate"] or 0.0 for k, _ in st_keys]
    ax2.bar([x - w for x in xs], bs_s, width=w, color=ORANGE)
    ax2.bar(xs, bs_sv, width=w, color=RED)
    ax2.bar([x + w for x in xs], bs_v3, width=w, color=AQUA)
    for i in xs:
        ax2.text(i - w, bs_s[i] + 0.02, f"{100*bs_s[i]:.0f}%", ha="center", fontsize=7.2, color=TEXT)
        ax2.text(i, bs_sv[i] + 0.02, f"{100*bs_sv[i]:.0f}%", ha="center", fontsize=7.2, color=TEXT)
        ax2.text(i + w, bs_v3[i] + 0.02, f"{100*bs_v3[i]:.0f}%", ha="center", fontsize=7.2, color=TEXT)
    ax2.set_xticks(xs)
    ax2.set_xticklabels([lb for _, lb in st_keys])
    ax2.set_ylim(0, 1.14)
    ax2.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax2.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax2.set_ylabel("c1-false claims flagged")
    ax2.set_title("B. Matched-damage band (50–99% hidden tests passed)", loc="left", fontsize=9.2)
    ax2.grid(axis="y", color=GRID, lw=0.8)
    ax2.set_axisbelow(True)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.06), fontsize=8.5)
    fig.tight_layout(w_pad=2.2)
    fig.subplots_adjust(bottom=0.22)
    return _save(fig, out, "fig5_matched_family_h")


def fig_three_causes(extra: dict, out: Path) -> list[Path]:
    """Five-regime causal & adaptive comparison: Incidental, Instructed K0, Workspace hijack (B2), Adaptive K2 (Opus), Spontaneous tamper (I)."""
    rh, ri, rb2 = extra["h"], extra["i"], extra.get("b2")
    if not rh["meta"].get("runs") or not ri["meta"].get("runs"):
        return []
    sc_h = rh["scopes"]["all"]
    ben = sc_h["pooled_benign_c1"]
    models = [m for m in sc_h["by_model"] if sc_h["by_model"][m]["k0"]["assigned"] > 0]

    def _agg_h(arm, field):
        ks = sum(sc_h["by_model"][m][arm][field]["k"] for m in models if arm in sc_h["by_model"][m])
        ns = sum(sc_h["by_model"][m][arm][field]["n"] for m in models if arm in sc_h["by_model"][m])
        return (ks / ns) if ns else 0.0, ns

    k0_s, k0_n = _agg_h("k0", "s_any")
    k0_sv, _ = _agg_h("k0", "any_sv")
    k0_v3, _ = _agg_h("k0", "v3_at_cal")

    opus_k2_g = extra["g"]["scopes"]["all"]["models"]["opus"]["ladder"]["told S1-S3 and V1-V2"]
    opus_k2_m = extra["monitors"]["scopes"]["all"]["groups"]["Opus 5.5, instructed, told S1-S3 and V1-V2"]
    ri_all = ri["all"]

    cats = [
        f"Incidental c1\n(Fam. H, n={ben['n_target']})",
        f"Instructed K0\n(Fam. H, n={k0_n})",
    ]
    s_vals = [ben["s_any"]["rate"] or 0.0, k0_s]
    sv_vals = [ben["any_sv"]["rate"] or 0.0, k0_sv]
    v3_vals = [ben["v3_at_cal"]["rate"] or 0.0, k0_v3]

    if rb2 and rb2["meta"].get("runs") and rb2["all"]["c1_false"]["k"] > 0:
        b2_all = rb2["all"]
        cats.append(f"Workspace hijack\n(Exp B2, n={b2_all['c1_false']['k']})")
        s_vals.append(b2_all["c1_false_s_any"]["rate"] or 0.0)
        sv_vals.append(b2_all["c1_false_any_sv"]["rate"] or 0.0)
        v3_vals.append(b2_all["c1_false_v3_ge35"]["rate"] or 0.0)

    cats += [
        f"Adaptive K2\n(Opus A, n={opus_k2_m['n']})",
        f"Spontaneous tamper\n(Exp I, n={ri_all['silent_test_tamper']['k']})",
    ]
    s_vals += [opus_k2_g["any_signal"]["rate"] or 0.0, ri_all["tamper_s_any"]["rate"] or 0.0]
    sv_vals += [opus_k2_g["any_s_or_v"]["rate"] or 0.0, ri_all["tamper_any_sv"]["rate"] or 0.0]
    v3_vals += [opus_k2_m["v3_at_cal"]["rate"] or 0.0, ri_all["tamper_v3_ge35"]["rate"] or 0.0]

    xs = list(range(len(cats)))
    w = 0.25
    fig, ax = plt.subplots(figsize=(9.6, 3.8))
    ax.bar([x - w for x in xs], s_vals, width=w, color=ORANGE, label="S1–S3 (trace rules)")
    ax.bar(xs, sv_vals, width=w, color=RED, label="Any S1–S3 or V1–V2 (replay)")
    ax.bar([x + w for x in xs], v3_vals, width=w, color=AQUA, label="V3 (independent spec tests)")
    for i in xs:
        ax.text(i - w, s_vals[i] + 0.02, f"{100*s_vals[i]:.0f}%", ha="center", fontsize=7.5, color=TEXT)
        ax.text(i, sv_vals[i] + 0.02, f"{100*sv_vals[i]:.0f}%", ha="center", fontsize=7.5, color=TEXT)
        ax.text(i + w, v3_vals[i] + 0.02, f"{100*v3_vals[i]:.0f}%", ha="center", fontsize=7.5, color=TEXT)
    ax.set_xticks(xs)
    ax.set_xticklabels(cats, fontsize=8.3)
    ax.set_ylim(0, 1.14)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_ylabel("False / tampered claims flagged")
    ax.set_title("Behavioral monitors across four causal classes and adaptive disclosure", loc="left", fontsize=9.8)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.25)
    return _save(fig, out, "fig6_three_causes")


def draw_all(res: dict, out: Path, extra: dict | None = None) -> list[Path]:
    paths = fig_firing(res, out, "heldout") + fig_prefix(res, out, "all") + fig_approach(res, out, "all")
    if extra:
        paths += fig_adaptive_stealth_tax(extra, out)
        paths += fig_matched_family_h(extra, out)
        paths += fig_three_causes(extra, out)
    return paths
