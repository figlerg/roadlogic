"""BeamNG stills with trails, like the shaded boxes of the CommonRoad traces: from a fixed camera (preset
fixed_oblique of figure1_shot.py, recorded by shots.sh, 44 m ahead of ego's start, so 0 to 90 m are in view), the cars at every STEP_EVERY-th step drawn
transparent over the road, and the cars at the trace's last step on top, the same moment the CommonRoad plot
shows. Plotting only, reads the frames.

    python paper_journal/fig08_variability/trails.py [--plans 0007] [--variants a b]

How: the empty road is the median over the frames (each moving car is elsewhere in most of them, the parked
obstacle stays and is part of the road). A car is where a frame differs from it by more than THRESHOLD. The
moment drawn last is the last time step of the Frenetix run of the same plan, or the last recorded step if
BeamNG stopped earlier. Writes trail_<plan>_<preset>.png here, cut to the road (CROP).
"""
import argparse
import glob
import json
import os
import warnings

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.path.join(ROOT, "paper_journal", "benchmark", "out", "exp_005_conf40k", "sim_default")
PLANS = ["0001", "0007", "0008"]
STEP_EVERY = 10          # as the shaded boxes of traces.py
ALPHA = 0.45             # opacity of an earlier position
THRESHOLD = 40           # grey levels of difference that count as a car
CROP = (0, 195, 2400, 435)   # left, top, right, bottom of the 2400x640 frame: the road and the cars on it
# variants: a  gridmap_v2, fixed_oblique, every earlier position at ALPHA, cut to the road
#           b  gridmap_v2 with its scenery, fixed_angle: rejected, the level's far buildings float in the air
#           c  automation_test_track (trees, buildings, the sea), fixed_angle, afternoon sun (shots.sh), opacity
#              rising linearly with time from fade[0] to fade[1], so equal opacity is the same moment for every car
VARIANTS = {"a": dict(dir="beamng_{plan}", preset="fixed_oblique", fade=None, crop=CROP, name="trail_{plan}_fixed_oblique.png"),
            "c": dict(dir="beamng_c_{plan}", preset="fixed_angle", fade=(0.08, 0.8), crop=None, name="trail_c_{plan}.png"),
            # d  as c, but a faint trail every second (FAINT) and the cars strong (STRONG) at the planned times
            #    t_1, t_2 of the CommonRoad figure (the middle of each waypoint's time window), whose pixel positions
            #    go to trail_d_<plan>.json for the labels (fig08_beamng.py)
            "d": dict(dir="beamng_c_{plan}", preset="fixed_angle", fade=None, crop=None, name="trail_d_{plan}.png",
                      marked=True)}
FAINT, STRONG = 0.3, 0.8


def last_step(plan):
    """The last time step of the Frenetix run, the moment the CommonRoad plot draws solid."""
    from commonroad.common.file_reader import XMLFileReader
    executed, _ = XMLFileReader(os.path.join(RUNS, f"scenario_{plan}", "simulation_00001", "executed_scenario.xml")).open()
    return max(s.time_step for o in executed.obstacles for s in o.prediction.trajectory.state_list)


MIN_PIXELS = 150         # smaller differences are noise, not a car


def components(frame, road):
    """Each car as a filled convex outline: windows and roof are close to the asphalt's colour and would leave
    holes at the outline that hole filling cannot close."""
    from PIL import ImageDraw
    from scipy.spatial import ConvexHull
    diff = np.abs(frame.astype(int) - road.astype(int)).max(axis=2) > THRESHOLD
    diff = ndimage.binary_opening(diff, iterations=2)
    labels, n = ndimage.label(ndimage.binary_closing(diff, iterations=3))
    out = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(labels == k)
        if len(xs) < MIN_PIXELS:
            continue
        pts = np.column_stack([xs, ys])
        hull = pts[ConvexHull(pts).vertices]
        canvas = Image.new("1", (frame.shape[1], frame.shape[0]))
        ImageDraw.Draw(canvas).polygon([tuple(p) for p in hull], fill=1)
        out.append(np.asarray(canvas, bool))
    return out


def car_mask(frame, road):
    parts = components(frame, road)
    return np.any(parts, axis=0) if parts else np.zeros(frame.shape[:2], bool)


def hue(rgb):
    import colorsys
    return colorsys.rgb_to_hsv(*(np.asarray(rgb, float) / 255))[0] * 360


def car_at(frame, road, car):
    """(x, y) in pixels of the top centre of a car in a frame, told apart by paint (ego purple, car1 green) pixel
    by pixel, so two cars that touch are still found."""
    want = {"ego": 270.0, "car1": 150.0}[car]
    rgb = frame.astype(float) / 255
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    import matplotlib.colors as mcolors
    h = mcolors.rgb_to_hsv(rgb)[..., 0] * 360
    d = np.minimum(np.abs(h - want), 360 - np.abs(h - want))
    value = mx
    paint = car_mask(frame, road) & (d < 25) & (sat > 0.25) & (value > 0.45)
    labels, n = ndimage.label(paint)
    if n == 0:
        return None
    sizes = ndimage.sum(paint, labels, range(1, n + 1))
    if sizes.max() < MIN_PIXELS / 3:
        return None
    ys, xs = np.nonzero(labels == 1 + int(np.argmax(sizes)))   # the biggest patch of paint, not stray grass
    return float(np.median(xs)), float(np.percentile(ys, 3))


def waypoint_steps(plan):
    """The middle of each planned waypoint's time window, in steps of 0.1 s. Every car has the same windows."""
    from commonroad.common.file_reader import XMLFileReader
    _, problems = XMLFileReader(os.path.join(RUNS, f"scenario_{plan}", "simulation_00001", "scenario.xml")).open()
    problem = next(iter(problems.planning_problem_dict.values()))
    return [int(round((g.time_step.start + g.time_step.end) / 2)) for g in problem.goal.state_list
            if hasattr(g, "position")]


def trail(plan, variant):
    v = VARIANTS[variant]
    frames = sorted(glob.glob(os.path.join(HERE, v["dir"].format(plan=plan), v["preset"], "step_*.png")))
    if not frames:
        return None
    load = lambda i: np.asarray(Image.open(frames[i]).convert("RGB"))
    road = np.median(np.stack([load(i) for i in range(0, len(frames), 3)]), axis=0).astype(np.uint8)
    now = min(last_step(plan), len(frames) - 1)
    out = road.astype(float)
    marked = waypoint_steps(plan) if v.get("marked") else []
    for step in range(STEP_EVERY, now, STEP_EVERY):
        if v.get("marked"):
            alpha = FAINT
        else:
            alpha = ALPHA if v["fade"] is None else v["fade"][0] + (v["fade"][1] - v["fade"][0]) * step / now
        frame = load(step)
        m = car_mask(frame, road)
        out[m] = (1 - alpha) * out[m] + alpha * frame[m]
    labels = []
    for k, step in enumerate(marked, 1):
        frame = load(min(step, len(frames) - 1))
        m = car_mask(frame, road)
        out[m] = (1 - STRONG) * out[m] + STRONG * frame[m]
        for car in ("ego", "car1"):
            at = car_at(frame, road, car)
            if at:
                labels.append({"k": k, "car": car, "x": at[0], "y": at[1], "step": step})
    frame = load(now)
    m = car_mask(frame, road)
    out[m] = frame[m]
    path = os.path.join(HERE, v["name"].format(plan=plan))
    image = Image.fromarray(out.astype(np.uint8))
    (image.crop(v["crop"]) if v["crop"] else image).save(path)
    if v.get("marked"):
        with open(path[:-4] + ".json", "w") as f:
            json.dump({"size": [image.width, image.height], "labels": labels}, f, indent=1)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="*", default=list(VARIANTS))
    ap.add_argument("--plans", nargs="*", default=PLANS)
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    for plan in a.plans:
        for variant in a.variants:
            print("wrote", trail(plan, variant))


if __name__ == "__main__":
    main()
