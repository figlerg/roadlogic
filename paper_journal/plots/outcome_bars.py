"""Bars of what became of every requested run, per experiment and method. Reads only
paper_journal/plots/outcomes/outcomes.json (outcome_data.py), never runs anything.

    python paper_journal/plots/outcome_bars.py

Writes outcomes/outcome_bars_vanilla.{png,pdf} and outcomes/outcome_bars_variability.{png,pdf}.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outcomes")
NAMES = {"exp_001": "Follow", "exp_002": "Overtake", "exp_003": "Overtake + 3rd actor",
         "exp_004": "Overtake + fixed lane", "exp_005": "Overtake + obstacle", "exp_006": "Change lane",
         "exp_007": "Dodge obstacle"}
BLUE, ORANGE, GREY, LIGHT = "#257de0", "#f47230", "#9c9c9c", "#dedede"
TEXT, TEXT2 = "#191919", "#666666"
# segment: (label, colour, hatch)
SEGMENTS = [("positive", "positive", BLUE, None),
            ("positive_collision", "positive, cars collided", BLUE, "////"),
            ("rejected", "rejected by the monitor", ORANGE, None),
            ("no_plan", "no plan exists", GREY, None),
            ("timeout", "planning timed out", LIGHT, None)]


def draw(group, title, path):
    data = json.load(open(os.path.join(OUT, "outcomes.json")))[group]
    exps = list(data)
    methods = list(next(iter(data.values())))
    n_m = len(methods)
    gap = 1.5
    fig_h = 0.7 + len(exps) * (n_m * 0.19 + gap * 0.19)
    fig, ax = plt.subplots(figsize=(7.2, fig_h))
    plt.rcParams["hatch.color"] = "white"
    plt.rcParams["hatch.linewidth"] = 1.2

    yticks, ylabels, y = [], [], 0.6
    group_centres = []
    for exp in exps:
        top = y
        for m in methods:
            b = data[exp][m]
            left = 0
            if b is not None:
                total = sum(b[k] for k, *_ in SEGMENTS)
                assert total == b["requested"], (exp, m, b)
                for key, _, colour, hatch in SEGMENTS:
                    w = b[key]
                    if w:
                        ax.barh(y, w, left=left, height=0.8, color=colour, hatch=hatch,
                                edgecolor="white", linewidth=1.0)
                    left += w
                pos = b["positive"] + b["positive_collision"]
                ax.text(b["requested"] * 1.012, y, f"{pos}", va="center", ha="left", fontsize=8, color=TEXT)
            else:
                ax.text(0.5, y, "not run", va="center", ha="left", fontsize=8, color=TEXT2)
            yticks.append(y)
            ylabels.append(m)
            y += 1
        group_centres.append((top - 0.95, exp))
        y += gap

    requested = next(iter(next(iter(data.values())).values()))["requested"]
    ax.set_yticks(yticks, ylabels, fontsize=8, color=TEXT)
    ax.invert_yaxis()
    ax.set_xlim(0, requested * 1.08)
    ax.set_xlabel(f"runs, out of {requested} requested (number right of the bar: positive runs)",
                  fontsize=8, color=TEXT2)
    ax.tick_params(axis="x", labelsize=8, colors=TEXT2)
    ax.tick_params(axis="y", length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(TEXT2)
    for centre, exp in group_centres:
        ax.text(0, centre, f"{exp[4:7]} {NAMES[exp[:7]]}", ha="left", va="center", fontsize=8.5,
                fontweight="bold", color=TEXT)

    handles = [Patch(facecolor=c, hatch=h, edgecolor="white", label=l) for _, l, c, h in SEGMENTS]
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.5 / fig_h))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 1 - 0.32 / fig_h), ncol=5,
               fontsize=7.5, frameon=False, handlelength=1.6, columnspacing=1.0)
    fig.text(0.01, 1 - 0.08 / fig_h, title, fontsize=10, color=TEXT, ha="left", va="top")
    fig.savefig(path + ".png", dpi=200, bbox_inches="tight")
    fig.savefig(path + ".pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    draw("vanilla", "Base experiments: 10 plans each, HSCC against now",
         os.path.join(OUT, "outcome_bars_vanilla"))
    draw("variability", "Variability experiments: 50 sampled instances each, HSCC against now",
         os.path.join(OUT, "outcome_bars_variability"))
