"""The BeamNG half of Fig. 8 as its own figure: the three runs of trails.py stacked, at the paper's width.
Plotting only, reads trail_<variant>_<plan>.png (and .json for the labels).

    python paper_journal/fig08_variability/fig08_beamng.py [--variants c d]

  c  the trails with opacity rising with time (fig08c_beamng.pdf)
  d  a faint trail every second and the cars strong at the planned times t_1, t_2, labelled like the waypoints
     of the CommonRoad figure (traces.py --variant b), so the two figures share their moments (fig08d_beamng.pdf)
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
COLOURS = {"ego": "#8000ff", "car1": "#80ffb4"}     # the CommonRoad plot's colours (rainbow colormap)
plt.rcParams.update({**latex_fonts(), "font.size": 8})


def dark(colour):
    h, _, s = colorsys.rgb_to_hls(*colors.to_rgb(colour))
    return colorsys.hls_to_rgb(h, 0.3, s)


def draw(variant):
    images = [np.asarray(Image.open(os.path.join(HERE, f"trail_{variant}_{p}.png")))[ROWS[0]:ROWS[1]] for p in PLANS]
    h, w = images[0].shape[:2]
    fig, axes = plt.subplots(len(PLANS), 1, figsize=(COLUMN_IN, COLUMN_IN * h / w * len(PLANS) * 1.02))
    for ax, image, plan in zip(axes, images, PLANS):
        ax.imshow(image)
        ax.set_axis_off()
        marks = os.path.join(HERE, f"trail_{variant}_{plan}.json")
        if os.path.exists(marks):
            placed = []
            for m in json.load(open(marks))["labels"]:
                c = dark(COLOURS[m["car"]])
                x = m["x"]
                while any(abs(x - px) < 60 and abs(m["y"] - py) < 40 for px, py in placed):
                    x += 62                      # a car that waits keeps its place, its labels side by side
                placed.append((x, m["y"]))
                ax.text(x, m["y"] - ROWS[0] - 18, f"$t_{{{m['k']}}}$", ha="center", va="bottom", fontsize=8,
                        color=c, bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor=c,
                                           linewidth=0.6, alpha=0.9))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0, hspace=0.03)
    out = os.path.join(HERE, f"fig08{variant}_beamng.pdf")
    fig.savefig(out, dpi=300)
    fig.savefig(out[:-4] + ".png", dpi=150)
    plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="*", default=["c", "d"])
    for variant in ap.parse_args().variants:
        print("wrote", draw(variant))


if __name__ == "__main__":
    main()
