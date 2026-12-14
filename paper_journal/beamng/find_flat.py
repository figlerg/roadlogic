"""Find flat, straight stretches along +x in a BeamNG level, for placing the CommonRoad road in a realistic level
(figures only, the benchmark runs on gridmap_v2). Loads the level with one parked car, samples the height of
whatever surface is below each point of a grid (terrain and static objects), and prints the stretches whose
height varies less than FLAT metres over LENGTH metres and over the road's width.

    python paper_journal/beamng/find_flat.py <level> [--half 1024] [--step 8] [--spawn x y z]

Writes paper_journal/beamng/flat_<level>.json: the grid and the candidates, best first.
"""
import argparse
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
HERE = os.path.dirname(os.path.abspath(__file__))
LENGTH = 160.0       # metres of the road the figures show, plus margin
WIDTH = 16.0         # three lanes and the shoulders
FLAT = 0.4           # metres of height difference allowed

SAMPLE = """local half, step = {half}, {step}
local out = {{}}
for y = -half, half, step do
  local row = {{}}
  for x = -half, half, step do
    local h = be:getSurfaceHeightBelow(vec3(x, y, 2000))
    row[#row + 1] = string.format('%.2f', h)
  end
  out[#out + 1] = table.concat(row, ',')
end
return table.concat(out, ';')"""


def candidates(heights, xs, ys, step):
    n_len, n_wid = int(LENGTH / step) + 1, max(int(WIDTH / step), 1) + 1
    found = []
    for j in range(len(ys) - n_wid + 1):
        for i in range(len(xs) - n_len + 1):
            patch = heights[j:j + n_wid, i:i + n_len]
            if np.isnan(patch).any() or (patch < -1e5).any():
                continue
            spread = float(patch.max() - patch.min())
            if spread < FLAT:
                found.append({"x": float(xs[i]), "y": float(ys[j] + (n_wid - 1) * step / 2),
                              "z": float(np.median(patch)), "spread": round(spread, 3)})
    return sorted(found, key=lambda c: c["spread"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("level")
    ap.add_argument("--half", type=int, default=1024)
    ap.add_argument("--step", type=int, default=8)
    ap.add_argument("--spawn", type=float, nargs=3, default=(0.0, 0.0, 500.0))
    a = ap.parse_args()
    from beamngpy import BeamNGpy, Scenario, Vehicle
    from commonroad_extensions.beamng.server import BeamNGServer
    server = BeamNGServer(log_path=os.path.join(HERE, f"find_flat_{a.level}.log")).start()
    try:
        bng = BeamNGpy(server.host, server.port)
        bng.open(launch=False)
        scenario = Scenario(a.level, "roadlogic_probe")
        scenario.add_vehicle(Vehicle("probe", model="etk800"), pos=tuple(a.spawn))
        scenario.make(bng)
        bng.scenario.load(scenario)
        reply = bng.control.queue_lua_command(SAMPLE.format(half=a.half, step=a.step), response=True)
        text = reply if isinstance(reply, str) else json.dumps(reply)
        rows = [[float(v) for v in r.split(",")] for r in str(reply).strip('"').split(";")]
        heights = np.array(rows)
        coords = np.arange(-a.half, a.half + 1, a.step, dtype=float)
        found = candidates(heights, coords, coords, a.step)
        out = os.path.join(HERE, f"flat_{a.level}.json")
        with open(out, "w") as f:
            json.dump({"level": a.level, "half": a.half, "step": a.step, "candidates": found[:200],
                       "heights": heights.round(2).tolist()}, f)
        print(f"{len(found)} flat stretches, best: {found[:5]}")
        print("wrote", out)
        del text
    finally:
        try:
            bng.disconnect()
        except Exception:
            pass
        server.stop()


if __name__ == "__main__":
    main()
