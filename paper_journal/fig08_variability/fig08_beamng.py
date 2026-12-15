"""The BeamNG half of Fig. 8 as its own figure: the three runs of trails.py stacked, at the paper's width.
Plotting only, reads trail_<variant>_<plan>.png (and .json for the labels).

    python paper_journal/fig08_variability/fig08_beamng.py [--variants c d]

  c  the trails with opacity rising with time (fig08c_beamng.pdf)
  d  a faint trail every second and the cars strong at the planned times t_1, t_2, labelled like the waypoints
     of the CommonRoad figure (traces.py --variant b), so the two figures share their moments (fig08d_beamng.pdf)
  e  d stacked, cut to the road the cars use (less tall, fig08e_beamng.pdf)
  f  d side by side, cut tight around the cars (one row, fig08f_beamng.pdf)
"""
import argparse
import colorsys
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as colors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "plots"))
from plot_config import COLUMN_IN, latex_fonts  # noqa: E402
from traces import PLANS  # noqa: E402

ROWS = (40, 1060)         # the part of the 2400x1100 frame shown: the skyline, the trees and the near road
# layouts: c, d  stacked, the whole view. e  the d trails stacked, cut to the road the cars use. f  the d trails
# side by side, cut tight around the cars. Each: (trails, rows, columns, side by side)
LAYOUTS = {"c": ("c", ROWS, (0, 2400), False), "d": ("d", ROWS, (0, 2400), False),
           "e": ("d", (330, 1010), (120, 2280), False), "f": ("d", (300, 1060), (220, 1760), True)}
COLOURS = {"ego": "#8000ff", "car1": "#80ffb4"}     # the CommonRoad plot's colours (rainbow colormap)
plt.rcParams.update({**latex_fonts(), "font.size": 8})


def dark(colour):
    h, _, s = colorsys.rgb_to_hls(*colors.to_rgb(colour))
    return colorsys.hls_to_rgb(h, 0.3, s)


def draw(variant):
    trails, rows, cols, side = LAYOUTS[variant]
    images = [np.asarray(Image.open(os.path.join(HERE, f"trail_{trails}_{p}.png")))[rows[0]:rows[1], cols[0]:cols[1]]
              for p in PLANS]
    h, w = images[0].shape[:2]
    n = len(PLANS)
    size = (COLUMN_IN, COLUMN_IN / n * h / w * 1.02) if side else (COLUMN_IN, COLUMN_IN * h / w * n * 1.02)
    fig, axes = plt.subplots(1 if side else n, n if side else 1, figsize=size)
    for ax, image, plan in zip(axes, images, PLANS):
        ax.imshow(image)
        ax.set_axis_off()
        marks = os.path.join(HERE, f"trail_{trails}_{plan}.json")
        if os.path.exists(marks):
            placed = []
            for m in json.load(open(marks))["labels"]:
                c = dark(COLOURS[m["car"]])
                x = m["x"] - cols[0]
                while any(abs(x - px) < 60 and abs(m["y"] - py) < 40 for px, py in placed):
                    x += 62                      # a car that waits keeps its place, its labels side by side
                placed.append((x, m["y"]))
                ax.text(x, m["y"] - rows[0] - 18, f"$t_{{{m['k']}}}$", ha="center", va="bottom",
                        fontsize=6 if side else 8, color=c,
                        bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor=c, linewidth=0.5, alpha=0.9))
    if side:
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0.02)
    else:
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0, hspace=0.03)
    out = os.path.join(HERE, f"fig08{variant}_beamng.pdf")
    fig.savefig(out, dpi=300)
    fig.savefig(out[:-4] + ".png", dpi=150)
    plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="*", default=list(LAYOUTS))
    for variant in ap.parse_args().variants:
        print("wrote", draw(variant))


if __name__ == "__main__":
    main()
