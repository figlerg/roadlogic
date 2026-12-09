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

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "result_bars")
WIDTH = 395.8225 / 72
COLOURS = {"HSCC": "#8c8c8c", "Frenetix": "#257de0", "BeamNG": "#f47230",
           "rise0.7, Frenetix": "#00b894", "rise0.7, BeamNG": "#6a4ce2"}
REST, UNPLANNED, TEXT = "#d9d9d9", "#f4f4f4", "#191919"
OLD = {"exp_001": "Follow", "exp_002": "Overtake", "exp_003": "Overtake + 3rd actor",
       "exp_004": "Overtake + fixed lane", "exp_005": "Overtake + obstacle", "exp_006": "Change lane",
       "exp_007": "Dodge obstacle"}
NEW = {"keep_scenario_scope": "keep, whole scenario", "keep_phase_scope": "keep, one behavior",
       "keep_lane_modifier": "keep_lane() modifier", "keep_relational_distance": "keep on a gap",
       "speed_relative": "relative speed", "duration_nested": "nested durations",
       "one_of_first_impossible": "one_of, first impossible"}

plt.rcParams.update({"font.size": 7, "font.family": "serif", "hatch.color": "white", "hatch.linewidth": 0.8})


def light(colour, amount=0.55):
    r, g, b = to_rgb(colour)
    return (r + (1 - r) * amount, g + (1 - g) * amount, b + (1 - b) * amount)


def panel(ax, group, names, title):
    y, ticks, labels, heads = 0.0, [], [], []
    for exp, bars in group.items():
        heads.append((y, names[exp]))
        y += 1
        for method, b in bars.items():
            if b is None:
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
            ticks.append(y)
            labels.append(method)
            y += 1
        y += 0.35
    ax.set_yticks(ticks, labels, fontsize=6.5)
    ax.tick_params(axis="y", length=0)
    for h, name in heads:
        ax.text(0, h + 0.15, name, fontsize=7, fontweight="bold", va="center", color=TEXT)
    ax.set_ylim(y - 0.6, -0.8)
    n = next(b for bars in group.values() for b in bars.values() if b)["requested"]
    ax.set_xlim(0, n * 1.07)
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


def examples(data):
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 4.0))
    panel(a, data["old"], OLD, "HSCC's examples, 10 plans each")
    panel(b, data["new"], NEW, "new examples, 10 plans each")
    fig.tight_layout(w_pad=1.5)
    legend(fig, 0.0)
    save(fig, "fig_examples")


def variability(data):
    group = data["variability"]
    n_bars = sum(1 for bars in group.values() for b in bars.values() if b)
    fig, ax = plt.subplots(figsize=(WIDTH, 0.6 + 0.135 * (n_bars + 1.35 * len(group))))
    panel(ax, group, {e: OLD[e[:7]] for e in group}, "variability experiments, 50 runs requested each")
    fig.tight_layout()
    legend(fig, 0.0, planning=True)
    save(fig, "fig_variability")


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
    planning(data)
