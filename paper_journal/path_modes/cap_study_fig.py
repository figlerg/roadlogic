"""Figures of the rise cap study (tests/demo.ipynb, section 13b), from saved plans only.

    python paper_journal/path_modes/cap_study_fig.py

Reads paper_journal/path_modes/out_cap_study/<run>/*.pkl and <run>.json, 20 plans of exp_002 (Overtake) per
run from diverse.py with 10000 conflicts per plan:
  rise0.3, rise0.7, rise0.9   the starting bound theta_0, the bound rises to 1 (as in the paper)
  cap1, cap0.9                theta_0 = 0.7, the bound rises to 1 or stops at 0.9 (DIVERSE_CAP)
  cap0.9_noextra              capped at 0.9 and no limit on extra horizons (DIVERSE_EXTRA=-1)
Writes fig_theta.{pdf,png} and fig_cap.{pdf,png} into the same folder. Run from the repository root.
"""
import glob
import json
import os
import pickle
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "paper_journal", "plots")]
from plot_config import figsize, paper_style  # noqa: E402

DATA = os.path.join(ROOT, "paper_journal", "path_modes", "out_cap_study")


def matrix(run):
    from commonroad_extensions.plan_execution.map_plan import compute_similarity_matrix
    plans = [pickle.load(open(f, "rb")) for f in sorted(glob.glob(os.path.join(DATA, run, "*.pkl")))]
    m = np.array(compute_similarity_matrix(plans, up_to_time=float("inf")))
    return m, json.load(open(os.path.join(DATA, f"{run}.json")))


def draw(runs, titles, name, fraction, per_plan_ticks=False):
    fig, axes = plt.subplots(1, len(runs), figsize=figsize(fraction, height=2.15))
    for ax, run, title in zip(axes, runs, titles):
        m, info = matrix(run)
        off = m[~np.eye(len(m), dtype=bool)]
        im = ax.imshow(m, cmap="hot", vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(title, fontsize=7)
        ax.set_xlabel(f"{len(m)} plans, mean {off.mean():.2f}, worst pair {off.max():.2f}", fontsize=6)
        per = info.get("per_plan") if per_plan_ticks else None
        if per:   # the bound each plan was found under (x) and its horizon (y)
            ax.set_xticks(range(len(per)), [f"{t:g}" for t, _ in per], fontsize=4, rotation=90)
            ax.set_yticks(range(len(per)), [f"h{h}" for _, h in per], fontsize=4)
        else:
            ax.set_xticks([])
            ax.set_yticks([])
    fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02, label="IoU similarity")
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(DATA, f"{name}.{ext}"), dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    paper_style()
    draw(["rise0.3", "rise0.7", "rise0.9"], [r"$\theta_0 = 0.3$", r"$\theta_0 = 0.7$", r"$\theta_0 = 0.9$"],
         "fig_theta", 1.0)
    draw(["cap1", "cap0.9", "cap0.9_noextra"],
         ["rises to 1 (paper)", r"capped at 0.9", r"capped at 0.9, no horizon limit"], "fig_cap", 1.0, True)
    print("wrote", DATA)
