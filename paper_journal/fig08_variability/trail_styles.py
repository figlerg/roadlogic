"""Three more ways to draw a BeamNG run over the empty road, for Fig. 8 (variants g, h, i). Plotting only, reads
the frames of a fixed camera (figure1_shot.py, recorded by shots.sh). Every variant marks the planned times t_1,
t_2 like the CommonRoad figure (traces.py --variant b).

    python paper_journal/fig08_variability/trail_styles.py [--frames beamng_views_{plan}/view_behind]
                                                         [--plans 0007] [--variants g h i]

  g  a noodle: each car's path as one uniform band in its colour, made of the car's paint in every frame,
     no single car drawn
  h  transparent cars every second, the cars solid only at t_2
  i  dots at every DOT_EVERY-th step along each car's path, so the dots are denser where the car is slower,
     the cars solid only at t_2
  d  as trails.py variant d: a faint trail every second and the cars strong at t_1 and t_2 (written as fig08j)

The empty road is the median of the frames, a car's paint is told apart by hue (trails.car_at). Writes
style_<variant>_<plan>.png and .json (the label positions) next to the frames' folder, and
fig08<variant>_beamng.pdf/.png, the three plans stacked.
"""
import argparse
import glob
import json
import os
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plots")]
from trails import STEP_EVERY, car_mask, last_step, waypoint_steps  # noqa: E402
from plot_config import COLUMN_IN, latex_fonts  # noqa: E402

PLANS = ["0001", "0007", "0008"]
HUES = {"ego": 270.0, "car1": 150.0}
PAINT = {"ego": (128, 0, 255), "car1": (90, 225, 160)}        # the noodle and dot colours, as the cars
NOODLE_ALPHA = 0.75
GHOST_ALPHA = 0.35
DOT_EVERY = 3                    # 0.3 s between two dots
DOT_RADIUS = 6
plt.rcParams.update({**latex_fonts(), "font.size": 8})


def paint_mask(frame, road, car):
    """The pixels of one car's paint in a frame: different from the road, of the car's hue, saturated."""
    rgb = frame.astype(float) / 255
    hsv = mcolors.rgb_to_hsv(rgb)
    d = np.abs(hsv[..., 0] * 360 - HUES[car])
    d = np.minimum(d, 360 - d)
    m = car_mask(frame, road) & (d < 25) & (hsv[..., 1] > 0.25) & (hsv[..., 2] > 0.45)
    labels, n = ndimage.label(m)
    if n == 0:
        return m
    sizes = ndimage.sum(m, labels, range(1, n + 1))
    return labels == 1 + int(np.argmax(sizes))          # the car, not stray grass


def centre(mask):
    ys, xs = np.nonzero(mask)
    return (float(np.median(xs)), float(np.median(ys))) if len(xs) > 20 else None


def top(mask):
    ys, xs = np.nonzero(mask)
    return (float(np.median(xs)), float(np.percentile(ys, 3))) if len(xs) > 20 else None


def draw(plan, folder, variant):
    frames = sorted(glob.glob(os.path.join(HERE, folder.format(plan=plan), "step_*.png")))
    load = lambda i: np.asarray(Image.open(frames[min(i, len(frames) - 1)]).convert("RGB"))
    road = np.median(np.stack([load(i) for i in range(0, len(frames), 3)]), axis=0).astype(np.uint8)
    now = min(last_step(plan), len(frames) - 1)
    marked = waypoint_steps(plan)
    out = road.astype(float)
    labels = []
    if variant == "g":
        for car in HUES:
            band = np.zeros(road.shape[:2], bool)
            for step in range(0, now + 1):
                band |= paint_mask(load(step), road, car)
            band = ndimage.binary_closing(band, iterations=2)
            out[band] = (1 - NOODLE_ALPHA) * out[band] + NOODLE_ALPHA * np.array(PAINT[car])
    if variant == "d":
        for step in range(STEP_EVERY, now + 1, STEP_EVERY):
            frame = load(step)
            m = car_mask(frame, road)
            out[m] = 0.7 * out[m] + 0.3 * frame[m]
        for step in marked:
            frame = load(step)
            m = car_mask(frame, road)
            out[m] = 0.2 * out[m] + 0.8 * frame[m]
    if variant == "h":
        for step in range(STEP_EVERY, now + 1, STEP_EVERY):
            frame = load(step)
            m = car_mask(frame, road)
            out[m] = (1 - GHOST_ALPHA) * out[m] + GHOST_ALPHA * frame[m]
    if variant == "i":
        from PIL import ImageDraw
        canvas = Image.fromarray(out.astype(np.uint8))
        pen = ImageDraw.Draw(canvas)
        for car in HUES:
            for step in range(0, now + 1, DOT_EVERY):
                c = centre(paint_mask(load(step), road, car))
                if c:
                    pen.ellipse([c[0] - DOT_RADIUS, c[1] - DOT_RADIUS, c[0] + DOT_RADIUS, c[1] + DOT_RADIUS],
                                fill=PAINT[car], outline=(255, 255, 255))
        out = np.asarray(canvas).astype(float)
    if variant in ("h", "i"):                 # the cars themselves only at t_2, solid
        frame = load(marked[-1])
        m = car_mask(frame, road)
        out[m] = frame[m]
    for k, step in enumerate(marked, 1):      # where each car is at t_k, for the labels
        frame = load(step)
        for car in HUES:
            at = top(paint_mask(frame, road, car))
            if at:
                labels.append({"k": k, "car": car, "x": at[0], "y": at[1], "step": step})
    base = os.path.join(HERE, f"style_{variant}_{plan}")
    Image.fromarray(out.astype(np.uint8)).save(base + ".png")
    with open(base + ".json", "w") as f:
        json.dump({"frames": folder.format(plan=plan), "labels": labels}, f, indent=1)
    return base + ".png"


def compose(variant, rows=None):
    import colorsys
    images = [np.asarray(Image.open(os.path.join(HERE, f"style_{variant}_{p}.png"))) for p in PLANS]
    rows = rows or (0, images[0].shape[0])
    images = [im[rows[0]:rows[1]] for im in images]
    h, w = images[0].shape[:2]
    fig, axes = plt.subplots(len(PLANS), 1, figsize=(COLUMN_IN, COLUMN_IN * h / w * len(PLANS) * 1.02))
    for ax, image, plan in zip(axes, images, PLANS):
        ax.imshow(image)
        ax.set_axis_off()
        placed = []
        for m in json.load(open(os.path.join(HERE, f"style_{variant}_{plan}.json")))["labels"]:
            hh, _, s = colorsys.rgb_to_hls(*[c / 255 for c in PAINT[m["car"]]])
            c = colorsys.hls_to_rgb(hh, 0.3, s)
            x = m["x"]
            while any(abs(x - px) < 60 and abs(m["y"] - py) < 40 for px, py in placed):
                x += 62
            placed.append((x, m["y"]))
            ax.text(x, m["y"] - rows[0] - 18, f"$t_{{{m['k']}}}$", ha="center", va="bottom", fontsize=8, color=c,
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor=c, linewidth=0.6, alpha=0.9))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0, hspace=0.03)
    # the d style here is the side view, the diagonal one of fig08_beamng.py keeps the name d
    out = os.path.join(HERE, f"fig08{'j' if variant == 'd' else variant}_beamng.pdf")
    fig.savefig(out, dpi=300)
    fig.savefig(out[:-4] + ".png", dpi=150)
    plt.close(fig)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", default="beamng_views_{plan}/view_behind")
    ap.add_argument("--plans", nargs="*", default=PLANS)
    ap.add_argument("--variants", nargs="*", default=["d", "g", "h", "i"])
    ap.add_argument("--compose", action="store_true", help="also stack the three plans into fig08<variant>_beamng")
    ap.add_argument("--rows", type=int, nargs=2, default=(90, 690),
                    help="the rows of the frame shown, default the sky to just below the road of view_side")
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    for variant in a.variants:
        for plan in a.plans:
            print("wrote", draw(plan, a.frames, variant), flush=True)
        if a.compose:
            print("wrote", compose(variant, rows=tuple(a.rows)), flush=True)


if __name__ == "__main__":
    main()
