"""The similarity figure (Fig. 7), redone: one row per strategy, one column per scenario, from the matrices
of similarity_data.py (never computes them). Below each heatmap the mean pairwise similarity (off the diagonal)
and in brackets the number of plans. Lower and darker is more varied.

    python paper_journal/plots/similarity_fig.py [--out paper_journal/plots/similarity/fig7_similarity.pdf]
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import rcParams  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "similarity")
from plot_config import COLUMN_IN  # noqa: E402  TCPS column width in inches
EXPS = [f"exp_00{i}" for i in range(1, 8)]
from plot_config import DIVERSE  # noqa: E402
ROWS = [("base", "base"), ("restarts", "refined"), ("rise", DIVERSE)]

from plot_config import latex_fonts  # noqa: E402  the paper's fonts (acmart), never Type 3
rcParams.update({**latex_fonts(), "font.size": 8})


def load(strategy, exp):
    path = os.path.join(DATA, f"{strategy}_{exp}.txt")
    return np.atleast_2d(np.loadtxt(path)) if os.path.exists(path) else None


def mean_off_diagonal(m):
    return m[~np.eye(len(m), dtype=bool)].mean()


def main(out, exps=EXPS, width=COLUMN_IN):
    """The heatmaps of exps (columns, titled by their number in Table 1) for every strategy (rows)."""
    fig, axes = plt.subplots(len(ROWS), len(exps), figsize=(width, 2.75))
    for r, (strategy, label) in enumerate(ROWS):
        for c, exp in enumerate(exps):
            ax = axes[r, c]
            ax.set_xticks([])
            ax.set_yticks([])
            m = load(strategy, exp)
            if m is None:
                ax.text(0.5, 0.5, "n/a", ha="center", va="center", transform=ax.transAxes, fontsize=7)
            else:
                im = ax.imshow(m, vmin=0, vmax=1, cmap="hot", interpolation="nearest")
                ax.set_xlabel(f"{mean_off_diagonal(m):.2f} ({len(m)})", fontsize=6.5, labelpad=1.5)
            if r == 0:
                ax.set_title(f"{exp[4:]}" if exp.startswith("exp_") else f"{c + 1:03d}", fontsize=8, pad=3)
            if c == 0:
                ax.set_ylabel(label, fontsize=8)
    fig.subplots_adjust(left=0.06, right=0.9, top=0.93, bottom=0.06, wspace=0.12, hspace=0.32)
    cax = fig.add_axes([0.92, 0.2, 0.015, 0.6])
    cb = fig.colorbar(im, cax=cax, ticks=[0, 0.5, 1])
    cb.set_label("IoU similarity", fontsize=7, labelpad=2)
    cb.ax.tick_params(labelsize=6.5)
    fig.savefig(out, bbox_inches="tight", pad_inches=0.01)
    fig.savefig(out[:-4] + ".png", dpi=220, bbox_inches="tight", pad_inches=0.01)
    print("wrote", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=None)
    p.add_argument("--all", action="store_true", help="all 14 scenarios at twice the column width, for the "
                                                       "supplementary material (similarity/fig7_similarity_all.pdf)")
    a = p.parse_args()
    if a.all:
        from plot_config import NEW_EXAMPLES
        main(a.out or os.path.join(DATA, "fig7_similarity_all.pdf"), EXPS + [n for n, _ in NEW_EXAMPLES], 2 * COLUMN_IN)
    else:
        main(a.out or os.path.join(DATA, "fig7_similarity.pdf"))
