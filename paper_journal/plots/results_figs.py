"""The paper's result bars. Reads only paper_journal/plots/result_bars/results.json (results_data.py).

    python paper_journal/plots/results_figs.py

Writes result_bars/fig_examples.{pdf,png} (HSCC's examples and the new ones, 10 plans each) and
result_bars/fig_variability.{pdf,png} (50 runs each), at the TCPS column width. Bar colour: who drove.
Bar length: positive runs, solid when clean, light when a car skipped a waypoint, hatched when two
cars collided. The rest of the bar, up to the requested runs: rejected by the monitor, and
(variability only) runs that never got a plan.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402
from plot_config import COLUMN_IN, METHOD_COLOURS, display, paper_style, tex  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "result_bars")
SIMILARITY = os.path.join(HERE, "similarity")
# whose plans a variability bar drove: the rerun of HSCC's restarts, or rise. HSCC's own plans have no matrix.
PLANS = {"Frenetix": "restarts", "BeamNG": "restarts", "rise0.7, Frenetix": "rise", "rise0.7, BeamNG": "rise"}
WIDTH = COLUMN_IN
COLOURS = METHOD_COLOURS
REST, UNPLANNED, TEXT = "#d9d9d9", "#f4f4f4", "#191919"
OLD = {"exp_001": "Follow", "exp_002": "Overtake", "exp_003": "Overtake + 3rd actor",
       "exp_004": "Overtake + fixed lane", "exp_005": "Overtake + obstacle", "exp_006": "Change lane",
       "exp_007": "Dodge obstacle"}
NEW = {"keep_scenario_scope": "keep, whole scenario", "keep_phase_scope": "keep, one behavior",
       "keep_lane_modifier": "keep_lane() modifier", "keep_relational_distance": "keep on a gap",
       "speed_relative": "relative speed", "duration_nested": "nested durations",
       "one_of_first_impossible": "one_of, first impossible"}

paper_style(**{"hatch.color": "white", "hatch.linewidth": 0.8})


def light(colour, amount=0.55):
    r, g, b = to_rgb(colour)
    return (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)


def mean_similarity(strategy, exp):
    """Mean pairwise IoU (off the diagonal) of similarity_data.py's matrix, None without one."""
    path = os.path.join(SIMILARITY, f"{strategy}_{exp}.txt")
    if not os.path.exists(path):
        return None
    m = np.atleast_2d(np.loadtxt(path))
    return m[~np.eye(len(m), dtype=bool)].mean() if len(m) > 1 else None


def similarity_column(ax, n, exp, rows):
    """One mean similarity per plan set, next to a bracket over the bars that drove it. The lower (more
    varied) of the two sets is coloured, the other grey."""
    sims = {k: mean_similarity(k, exp) for k in rows}
    sims = {k: v for k, v in sims.items() if v is not None}
    best = min(sims, key=sims.get) if len(sims) > 1 else None
    for k, v in sims.items():
        top, bottom = min(rows[k]) - 0.35, max(rows[k]) + 0.35
        ax.plot([n * 1.075] * 2, [top, bottom], color="#9c9c9c", linewidth=0.6, clip_on=False)
        win = k == best
        ax.text(n * 1.13, (top + bottom) / 2, (r"\textbf{%.2f}" if win else "%.2f") % v, va="center", ha="right",
                fontsize=6.5, color=COLOURS["rise0.7, Frenetix" if k == "rise" else "Frenetix"] if win else "#8c8c8c")


def panel(ax, group, names, title, similarity=False, hide=()):
    y, ticks, labels, heads = 0.0, [], [], []
    n = next(b for bars in group.values() for b in bars.values() if b)["requested"]
    for exp, bars in group.items():
        heads.append((y, names[exp]))
        y += 1
        rows = {}  # plan set -> y of its bars, for the similarity column
        for method, b in bars.items():
            if b is None or method in hide:
                continue
            c = COLOURS[method]
            n = b["requested"]
            left = 0
            unplanned = b.get("unplanned", 0)
            rejected = n - b["clean"] - b["skipped"] - b["collided"] - unplanned
            for w, colour, hatch in ((b["clean"], c, None), (b["skipped"], light(c), None),
                                     (b["collided"], c, "//////"), (rejected, REST, None), (unplanned, UNPLANNED, None)):
                if w:
                    ax.barh(y, w, left=left, height=0.78, color=colour, hatch=hatch, edgecolor="white", linewidth=0.5)
                left += w
            pos = b["clean"] + b["skipped"] + b["collided"]
            ax.text(n * 1.015, y, str(pos), va="center", fontsize=6.5, color=TEXT)
            if method in PLANS:
                rows.setdefault(PLANS[method], []).append(y)
            ticks.append(y)
            labels.append(f"refined, {method}" if similarity and PLANS.get(method) == "restarts" else method)
            y += 1
        if similarity:
            similarity_column(ax, n, exp[:7], rows)
        y += 0.35
    ax.set_yticks(ticks, [tex(display(l)) for l in labels], fontsize=6.5)
    ax.tick_params(axis="y", length=0)
    for h, name in heads:
        ax.text(0, h + 0.15, r"\textbf{" + tex(name) + "}", fontsize=7, va="center", color=TEXT)
    ax.set_ylim(y - 0.6, -0.8)
    ax.set_xlim(0, n * (1.13 if similarity else 1.07))
    if similarity:
        ax.text(n * 1.13, -0.8, "similarity", va="bottom", ha="right", fontsize=6.5, color="#6b6b6b")
    ax.set_xticks([0, n / 2, n], [0, int(n / 2), n])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#9c9c9c")
    ax.set_title(title, loc="left", fontsize=7.5)


def legend(fig, y, planning=False):
    key = [Patch(facecolor="#555555", label="positive"), Patch(facecolor=light("#555555"), label="positive, skipped a waypoint"),
           Patch(facecolor="#555555", hatch="//////", edgecolor="white", label="positive, cars collided"),
           Patch(facecolor=REST, label="rejected by the monitor")]
    if planning:
        key.append(Patch(facecolor=UNPLANNED, edgecolor="#bbbbbb", linewidth=0.5, label="no plan or timeout"))
    fig.legend(handles=key, loc="upper center", bbox_to_anchor=(0.5, y), ncol=len(key), frameon=False, fontsize=6.5,
               handlelength=1.5, columnspacing=1.0)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=220, bbox_inches="tight")
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight")
    plt.close(fig)


def examples(data, hide=(), name="fig_examples"):
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 4.0 if not hide else 3.3))
    panel(a, data["old"], OLD, "HSCC's examples, 10 plans each", hide=hide)
    panel(b, data["new"], NEW, "new examples, 10 plans each", hide=hide)
    fig.tight_layout(w_pad=1.5)
    legend(fig, 0.0)
    save(fig, name)


def variability(data, hide=(), name="fig_variability"):
    group = data["variability"]
    n_bars = sum(1 for bars in group.values() for m, b in bars.items() if b and m not in hide)
    fig, ax = plt.subplots(figsize=(WIDTH, 0.6 + 0.135 * (n_bars + 1.35 * len(group))))
    panel(ax, group, {e: OLD[e[:7]] for e in group}, "variability experiments, 50 runs requested each",
          similarity=True, hide=hide)
    fig.tight_layout()
    legend(fig, 0.0, planning=True)
    save(fig, name)


def planning(data):
    times = data["planning"]
    exps = list(times)
    fig, ax = plt.subplots(figsize=(WIDTH, 2.9))
    y = 0.0
    ticks, labels = [], []
    for k, exp in enumerate(exps):
        if k == len(OLD):
            y += 0.6
        old, new = times[exp]["HSCC"], times[exp]["now"]
        ax.barh(y - 0.2, old, height=0.38, color=COLOURS["HSCC"])
        ax.barh(y + 0.2, new, height=0.38, color=COLOURS["Frenetix"])
        ratio = old / new
        note = f"{ratio:.1f}x faster" if ratio >= 1.1 else (f"{1 / ratio:.1f}x slower" if ratio <= 0.9 else "same")
        ax.text(max(old, new) * 1.15, y, note, va="center", fontsize=6.5, color=TEXT)
        ticks.append(y)
        labels.append(OLD[exp[:7]] + (" (var.)" if exp.endswith("_b") else ""))
        y += 1
    ax.set_yticks(ticks, labels, fontsize=6.5)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(y - 0.4, -0.7)
    ax.set_xscale("log")
    ax.set_xlim(8, 1.5e5)
    ax.set_xlabel("planning time for all plans of an experiment [s], log scale", fontsize=6.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#9c9c9c")
    ax.legend(handles=[Patch(facecolor=COLOURS["HSCC"], label="HSCC"), Patch(facecolor=COLOURS["Frenetix"], label="now")],
              loc="lower right", frameon=False, fontsize=6.5)
    ax.set_title("planning time, HSCC against now (same machine)", loc="left", fontsize=7.5)
    fig.tight_layout()
    save(fig, "fig_planning")


if __name__ == "__main__":
    data = json.load(open(os.path.join(OUT, "results.json")))
    examples(data)
    variability(data)
    # the same without HSCC's own runs, if the paper only mentions them in the text
    examples(data, hide=("HSCC",), name="fig_examples_nohscc")
    variability(data, hide=("HSCC",), name="fig_variability_nohscc")
    planning(data)
