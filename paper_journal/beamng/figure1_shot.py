"""Still frames of one plan in BeamNG, for Figure 1 next to the CommonRoad picture. Data generation only,
figure1_compose.py makes the figure and the videos from the frames (both run by reproduce_figure1.sh).

Runs the plan like run_beamng.py (fresh BeamNG, deterministic steps) and saves a PNG per recorded step (0.1 s)
from each camera preset into <out>/<preset>/. The cars are painted like Figure 1: the overtaking car (ego,
v1 in the paper) purple and the other one (car1, v2) red. Needs a renderer and no other BeamNG running,
since stopping BeamNG kills every BeamNG process.

    python paper_journal/beamng/figure1_shot.py [--plan <pkl>] [--out <folder>] [--presets side chase]
"""
import argparse
import os
import pickle
import sys
import time
import warnings

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

# The plan of the CommonRoad picture in Figure 1 (paper/02_trajectory_vis/01_overtake/out_original_replan/
# different_plan_readme.txt)
PLAN = os.path.join(ROOT, "paper", "02_trajectory_vis", "01_overtake", "out_original_replan", "serialized_models",
                    "0001.pkl")
OUT = os.path.join(ROOT, "paper_journal", "beamng", "figure1")
PAINT = {"ego": (0.55, 0.25, 0.9, 1.0), "car1": (0.85, 0.12, 0.12, 1.0)}

# Camera presets, relative to the followed point (x along the road, the road centre line, the ground):
# position (back, right, up), the point looked at (ahead, left), field of view and image size.
PRESETS = {
    "side": dict(pos=(-6.0, -22.0, 14.0), look=(4.0, 0.0), fov=30, size=(2000, 600)),
    "chase": dict(pos=(-14.0, -6.0, 9.0), look=(14.0, 0.5), fov=45, size=(1600, 700)),
    "wide": dict(pos=(-4.0, -40.0, 26.0), look=(6.0, 0.0), fov=34, size=(2000, 700)),
}


class StillRecorder:
    """A camera per preset, moved with the followed car before each step. Saved as PNG."""
    substeps = 1

    def __init__(self, bng, out, presets=tuple(PRESETS)):
        self.bng, self.out, self.cameras, self.saved = bng, out, {}, 0
        self.presets = {name: PRESETS[name] for name in presets}
        for name in self.presets:
            os.makedirs(os.path.join(out, name), exist_ok=True)

    def _pose(self, preset, x, road_y, z):
        bx, ry, up = preset["pos"]
        ax, ly = preset["look"]
        pos = np.array([x + bx, road_y + ry, z + up])
        d = np.array([x + ax, road_y + ly, z]) - pos
        return tuple(pos), tuple(d / np.linalg.norm(d))

    def frame(self, x, road_y, ground_z=0.0):
        from beamngpy.sensors import Camera
        from commonroad_extensions.beamng.video import HIDE_SCENERY
        if not self.cameras:
            self.bng.control.queue_lua_command(HIDE_SCENERY, response=True)
        for name, preset in self.presets.items():
            pos, direction = self._pose(preset, x, road_y, ground_z)
            if name not in self.cameras:
                self.cameras[name] = Camera(f"roadlogic_{name}", self.bng, pos=pos, dir=direction, up=(0, 0, 1),
                                            resolution=preset["size"], field_of_view_y=preset["fov"],
                                            near_far_planes=(0.1, 800.0), is_render_annotations=False,
                                            is_render_depth=False, is_static=True, is_dir_world_space=True,
                                            requested_update_time=-1.0)
            camera = self.cameras[name]
            camera.set_position(pos)
            camera.set_direction(direction)
            request = camera.send_ad_hoc_poll_request()
            t0 = time.time()
            while not camera.is_ad_hoc_poll_request_ready(request) and time.time() - t0 < 10:
                time.sleep(0.02)
            image = camera.collect_ad_hoc_poll_request(request).get("colour")
            if image is not None:
                image.convert("RGB").save(os.path.join(self.out, name, f"step_{self.saved:04d}.png"))
        self.saved += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", default=PLAN)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--presets", nargs="*", default=["side"], choices=list(PRESETS))
    # The HSCC plans (paper/) number the lanes -1, 0, 1 around the start lane, the current encoding uses the
    # lanelet ids 1, 2, 3, so the Figure 1 plan needs a shift of 2.
    ap.add_argument("--lane-shift", type=int, help="default 2 for a plan under paper/, else 0")
    ap.add_argument("--paint", nargs="*", default=[], metavar="CAR=R,G,B",
                    help="colour per car instead of PAINT, e.g. car1=0.5,1,0.7 (grey for cars in neither)")
    a = ap.parse_args()
    if a.lane_shift is None:
        a.lane_shift = 2 if os.path.abspath(a.plan).startswith(os.path.join(ROOT, "paper") + os.sep) else 0
    warnings.simplefilter("ignore")
    from commonroad_extensions.beamng import execute
    from commonroad_extensions.plan_execution.map_plan import map_plan_beamng
    with execute.Session(os.path.join(a.out, "logs")) as session:
        session.start()
        with open(a.plan, "rb") as f:
            model = pickle.load(f)
        for h in model.holds:                  # holds(state(car, loc(x, lane), dyn(...)), t)
            h[0][1].arguments[1] += a.lane_shift
        plan = map_plan_beamng(session.road, model, anchor_lane_idx=1)
        paint = dict(PAINT, **{k: tuple(float(v) for v in rgb.split(",")) + (1.0,)
                               for k, rgb in (p.split("=") for p in a.paint)})
        execute.COLOURS = [paint.get(name, (0.5, 0.5, 0.5, 1.0)) for name in plan["agents"]]
        recorder = StillRecorder(session.bng, a.out, a.presets)
        execute.run(session.bng, session.layout, plan, recorder=recorder, name="roadlogic_figure1")
        for camera in recorder.cameras.values():
            camera.remove()
    print(f"wrote {recorder.saved} steps per preset into {a.out}")


if __name__ == "__main__":
    main()
