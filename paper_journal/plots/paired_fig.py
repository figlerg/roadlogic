"""Frenetix and BeamNG in one figure: per scenario two bars side by side (F, B), outcome fractions on top and the
time per plan below, so the backends compare even though Frenetix ran several simulations at once and BeamNG
one at a time. Reads only the staged folders of compare_paper_figures.py (logs/<exp>.json, times/<exp>/out/
times.jsonl), never runs anything.

    python paper_journal/plots/paired_fig.py

Writes compare/paired/<name>.{pdf,png} for the base pipeline (all 14 examples), HSCC's refined strategy and
the feedback strategy. Time per plan: each step's total over the plans of the experiment. Planning is the
same for both bars (one plan set), BeamNG's instrumentation and monitoring appear once time_judge.py has
timed them.
"""
import glob
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from plot_config import COLUMN_IN, latex_fonts, tex  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COMPARE = os.path.join(HERE, "compare")
OUT = os.path.join(COMPARE, "paired")
plt.rcParams.update({**latex_fonts(), "font.size": 7, "hatch.linewidth": 0.6})

POSITIVE, NEGATIVE, TIMEOUT = "#4C72B0", "#DD8452", "#888888"
STEPS = [("plan", "Plan", "#F7B7A3"), ("execute", "Exec.", "#A7C7E7"), ("instrument", "Instr.", "#C6B8E3"),
         ("monitor", "Mon.", "#FDDFA9")]
ALIAS = {"variability_experiments": "plan", "generate-osc-scenarios": "plan", "execute-all-scenarios": "execute",
         "compute-metrics": "instrument", "generate-summary": "monitor"}
NAMES = {1: "Follow", 2: "Overtake", 3: "Overtake + 3rd actor", 4: "Overtake + fixed lane", 5: "Overtake + obstacle",
         6: "Change lane", 7: "Dodge obstacle", 8: "keep, whole scenario", 9: "keep, one behavior",
         10: "keep_lane() modifier", 11: "keep on a gap", 12: "relative speed", 13: "nested durations",
         14: "one_of, first impossible"}
FIGURES = [  # name, Frenetix folder, BeamNG folder, log pattern
    ("base_all", "journal_all", "journal_all_beamng", "exp_0[0-9][0-9].json"),
    ("refined", "journal", "journal_beamng", "exp_*_b.json"),
    ("feedback", "journal_feedback_conf40k", "journal_feedback_conf40k_beamng", "exp_*_f.json"),
]


def outcome(log):
    """Fractions (clean, deviated, collided, negative, timeout) of a summary_log.json."""
    total = log.get("total_runs", 0) or 1
    collided = set(log.get("positive collided traces", []))
    deviated = set(log.get("positive deviated traces", [])) - collided
    positive = log.get("num_positive_traces", 0)
    negative = max(log.get("successful_runs", 0) - positive, 0)
    return [(positive - len(deviated) - len(collided)) / total, len(deviated) / total, len(collided) / total,
            negative / total, log.get("num_timeout", 0) / total]


def per_plan(folder, exp, runs):
    path = os.path.join(folder, "times", exp, "out", "times.jsonl")
    steps = {}
    if os.path.exists(path):
        for line in open(path):
            row = json.loads(line)
            key = ALIAS.get(row["step"], row["step"])
            steps[key] = steps.get(key, 0) + row["seconds"]
    return [steps.get(k, 0) / max(runs, 1) for k, _, _ in STEPS]


def load(folder, pattern):
    rows = {}
    for path in sorted(glob.glob(os.path.join(COMPARE, folder, "logs", pattern))):
        exp = os.path.basename(path)[:-5]
        log = json.load(open(path))
        rows[exp] = (outcome(log), per_plan(os.path.join(COMPARE, folder), exp, log.get("total_runs", 0)))
    return rows


def label(exp):
    num = int(re.match(r"exp_(\d+)", exp).group(1))
    return tex(f"{num:03d} {NAMES.get(num, exp)}")


def draw(name, frenetix, beamng, pattern):
    f, b = load(frenetix, pattern), load(beamng, pattern)
    exps = [e for e in f if e in b]
    if not exps:
        return None
    x = np.arange(len(exps))
    w = 0.38
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(COLUMN_IN, 3.6), sharex=True,
                                      gridspec_kw={"height_ratios": [1.7, 1.2]})
    for offset, rows, tag in ((-w / 2 - 0.01, f, "F"), (w / 2 + 0.01, b, "B")):
        fr = np.array([rows[e][0] for e in exps]).T
        base = np.zeros(len(exps))
        for values, colour, hatch, fill in ((fr[0], POSITIVE, None, True), (fr[1], POSITIVE, "////", False),
                                             (fr[2], POSITIVE, "xxxx", False), (fr[3], NEGATIVE, None, True),
                                             (fr[4], TIMEOUT, None, True)):
            top.bar(x + offset, values, w, bottom=base, color=colour if fill else "white", edgecolor=colour,
                    hatch=hatch, linewidth=0.5 if hatch else 0)
            base += values
        for xi in x:
            top.text(xi + offset, 1.02, tag, ha="center", va="bottom", fontsize=5.5, color="#555555")
        times = np.array([rows[e][1] for e in exps]).T
        base = np.zeros(len(exps))
        for values, (_, _, colour) in zip(times, STEPS):
            bottom.bar(x + offset, values, w, bottom=base, color=colour, linewidth=0)
            base += values
    # log scale, so the short planning and monitoring parts stay readable. The bars are stacked, each part
    # spans from the sum before it to the sum with it
    tallest = max(sum(rows[e][1]) for rows in (f, b) for e in exps)
    shortest = min(rows[e][1][0] for rows in (f, b) for e in exps if rows[e][1][0] > 0)
    bottom.set_yscale("log")
    bottom.set_ylim(shortest / 2, tallest * 2.5)
    top.set_ylim(0, 1.1)
    top.set_yticks([0, 0.5, 1])
    top.set_ylabel("fraction of runs")
    bottom.set_ylabel("seconds per plan")
    bottom.set_xticks(x, [label(e) for e in exps], rotation=35, ha="right", fontsize=6)
    for ax in (top, bottom):
        ax.grid(axis="y", linestyle="--", alpha=0.3)
        ax.tick_params(axis="x", length=0)
    key = [Patch(facecolor=POSITIVE, label="positive"),
           Patch(facecolor="white", edgecolor=POSITIVE, hatch="////", label="positive, plan not followed"),
           Patch(facecolor="white", edgecolor=POSITIVE, hatch="xxxx", label="positive, collision"),
           Patch(facecolor=NEGATIVE, label="negative"), Patch(facecolor=TIMEOUT, label="no plan or timeout")]
    top.legend(handles=key, loc="lower center", bbox_to_anchor=(0.5, 1.07), ncol=3, frameon=False, fontsize=6)
    bottom.legend(handles=[Patch(facecolor=c, label=l) for _, l, c in STEPS], loc="lower center",
                  bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=6)
    fig.text(0.99, 0.005, "F: Frenetix, B: BeamNG", ha="right", va="bottom", fontsize=6, color="#555555")
    fig.tight_layout(h_pad=1.6)
    os.makedirs(OUT, exist_ok=True)
    for ext, kw in (("pdf", {}), ("png", {"dpi": 220})):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), bbox_inches="tight", **kw)
    plt.close(fig)
    return os.path.join(OUT, f"{name}.pdf")


if __name__ == "__main__":
    for args in FIGURES:
        print("wrote", draw(*args))
