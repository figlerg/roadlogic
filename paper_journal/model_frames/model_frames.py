"""The ASP model frames figure ("Selected frames from the ASP model output") for the running example
traffic.overtake_keep, in the style of HSCC's paper/01_model_vis/model_vis.py: per frame the fluents at one
time step, each vehicle a labelled box at its segment and lane. Plotting only, reads a stored plan.

    python paper_journal/model_frames/model_frames.py

The plan is 0001 of paper_journal/benchmark/out/keep_duration_phase (spec benchmark/specs/
keep_duration_phase.osc, Listing traffic.overtake_keep), whose Frenetix run is positive. Its goal atom
goal(3,6,9,9) says goal1, goal2 and goal3 are reached at steps 3, 6 and 9, so those are the frames.
Lanes are the lanelets of the 3-lane map (1 left, 3 right), v2 keeps lane 2. ego is v1, car1 is v2.
Writes frame_000k.pdf/.png for every step and frames.gif, and the paper's figure stacked.pdf/.png: the
goal steps as three panels just tall enough for the lanes, with one shared segment axis.
"""
import os
import pickle
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "paper_journal", "plots")]
from plot_config import COLUMN_IN, latex_fonts  # noqa: E402

PLAN = os.path.join(ROOT, "paper_journal", "benchmark", "out", "keep_duration_phase", "serialized_models", "0001.pkl")
NAMES = {"ego": "v1", "car1": "v2"}
plt.rcParams.update({**latex_fonts(), "font.size": 8})


def states(model):
    """{time step: {car: (segment, lane)}} from the plan's holds atoms."""
    out = {}
    for atom in model.holds:
        m = re.match(r"holds\(state\((\w+),loc\((-?\d+),(-?\d+)\),dyn\((-?\d+),(-?\d+)\)\),(\d+)\)", str(atom))
        if m:
            out.setdefault(int(m.group(6)), {})[m.group(1)] = (int(m.group(2)), int(m.group(3)))
    return out


def frame(at, t, segments, lanes):
    fig, ax = plt.subplots(figsize=(COLUMN_IN, 1.0))
    for car, (s, lane) in sorted(at[t].items()):
        ax.text(s, -lane, NAMES.get(car, car), ha="center", va="center", fontsize=9,
                bbox=dict(boxstyle="round,pad=0.3", edgecolor="black", facecolor="white", linewidth=0.8))
    x_min, x_max = min(segments) - 3, max(segments) + 3     # room for the boxes at the ends
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(-max(lanes) - 1, -min(lanes) + 1)
    ax.set_xticks(np.arange(x_min, x_max))
    ax.set_xticklabels([str(x) if x % 10 == 0 else "" for x in range(x_min, x_max)])
    yticks = np.arange(-max(lanes) - 1, -min(lanes) + 2)
    ax.set_yticks(yticks, [str(-y) if min(lanes) <= -y <= max(lanes) else "" for y in yticks])
    ax.set_xlabel("segment")
    ax.set_ylabel("lane")
    ax.grid(True, linewidth=0.4)
    ax.set_title(f"Fluents at time: {t}", fontsize=8)
    path = os.path.join(HERE, f"frame_{t:04d}")
    fig.savefig(path + ".pdf", bbox_inches="tight")
    fig.savefig(path + ".png", bbox_inches="tight", dpi=250)
    plt.close(fig)
    return path + ".png"


PAPER_STEPS = (3, 6, 9)          # goal1, goal2, goal3 of goal(3,6,9,9)
PANEL_CM = 1.2                   # the three lanes of one panel, at the text width
TEXT_PT = 9                      # acmart's caption size, so the figure reads like the text around it


def stacked(at, segments, lanes, steps=PAPER_STEPS):
    """The paper's figure: one panel per step, lanes 1 (top) to 3, no room above or below them."""
    x_min, x_max = min(segments) - 3, max(segments) + 3
    with plt.rc_context({"font.size": TEXT_PT}):
        panel_in = PANEL_CM / 2.54
        fig, axes = plt.subplots(len(steps), 1, sharex=True,
                                 figsize=(COLUMN_IN, panel_in * len(steps) + 0.62),
                                 gridspec_kw={"hspace": 0.12})
        for ax, t in zip(axes, steps):
            for car, (s, lane) in sorted(at[t].items()):
                ax.text(s, -lane, NAMES.get(car, car), ha="center", va="center", fontsize=TEXT_PT - 1,
                        bbox=dict(boxstyle="round,pad=0.12", edgecolor="black", facecolor="white", linewidth=0.6))
            ax.set_ylim(-max(lanes) - 0.5, -min(lanes) + 0.5)
            ax.set_yticks([-l for l in lanes], [str(l) for l in lanes], fontsize=TEXT_PT - 2)
            ax.set_xticks(np.arange(x_min, x_max + 1), minor=True)
            ax.grid(True, which="both", axis="x", linewidth=0.3, color="#cccccc")
            for lane in lanes[:-1]:
                ax.axhline(-lane - 0.5, color="#999999", linewidth=0.4, linestyle="--")
            ax.text(0.008, 0.5, f"$t = {t}$", transform=ax.transAxes, ha="left", va="center",
                    fontsize=TEXT_PT - 1, bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"))
            ax.tick_params(axis="x", which="both", length=0)
        axes[1].set_ylabel("lane")
        axes[-1].set_xlim(x_min, x_max)
        axes[-1].set_xticks([x for x in range(x_min, x_max + 1) if x % 10 == 0])
        axes[-1].tick_params(axis="x", which="major", length=2.5, labelsize=TEXT_PT - 2)
        axes[-1].set_xlabel("segment", fontsize=TEXT_PT - 1)
        # the panels fill the width, so the PDF is the text width and is included without scaling
        fig.subplots_adjust(left=0.085, right=0.995, top=0.995, bottom=0.2)
        path = os.path.join(HERE, "stacked")
        fig.savefig(path + ".pdf")
        fig.savefig(path + ".png", dpi=250)
        plt.close(fig)
    return path + ".pdf"


def main():
    with open(PLAN, "rb") as f:
        model = pickle.load(f)
    at = states(model)
    segments = sorted({s for row in at.values() for s, _ in row.values()})
    lanes = [1, 2, 3]
    pngs = [frame(at, t, segments, lanes) for t in sorted(at)]
    from PIL import Image
    images = [Image.open(p).convert("RGB") for p in pngs]
    w, h = max(i.width for i in images), max(i.height for i in images)
    padded = []
    for i in images:
        canvas = Image.new("RGB", (w, h), "white")
        canvas.paste(i, (0, 0))
        padded.append(canvas)
    padded[0].save(os.path.join(HERE, "frames.gif"), save_all=True, append_images=padded[1:], duration=750, loop=0)
    print("goal", model.goal, "wrote", len(pngs), "frames, frames.gif and", stacked(at, segments, lanes))


if __name__ == "__main__":
    main()
