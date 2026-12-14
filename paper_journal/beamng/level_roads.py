"""The nodes of a BeamNG level's AI road network near a point, to line our road up with a road of the level
(figures only). Loads the level with one parked car and prints the nodes within RADIUS metres, with their road
width, and a straight line fitted through them: its heading and where it passes the point.

    python paper_journal/beamng/level_roads.py <level> <x> <y> [--radius 120] [--spawn x y z]

Writes paper_journal/beamng/roads_<level>.json.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
HERE = os.path.dirname(os.path.abspath(__file__))

NODES = """local m = map.getMap()
local out = {{}}
for id, n in pairs(m.nodes) do
  local dx, dy = n.pos.x - ({x}), n.pos.y - ({y})
  if dx * dx + dy * dy < {r} * {r} then
    out[#out + 1] = string.format('%s,%.2f,%.2f,%.2f,%.2f', id, n.pos.x, n.pos.y, n.pos.z, n.radius)
  end
end
return table.concat(out, ';')"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("level")
    ap.add_argument("x", type=float)
    ap.add_argument("y", type=float)
    ap.add_argument("--radius", type=float, default=120.0)
    ap.add_argument("--spawn", type=float, nargs=3, default=(0.0, 0.0, 500.0))
    a = ap.parse_args()
    from beamngpy import BeamNGpy, Scenario, Vehicle
    from commonroad_extensions.beamng.server import BeamNGServer
    server = BeamNGServer(log_path=os.path.join(HERE, f"level_roads_{a.level}.log")).start()
    try:
        bng = BeamNGpy(server.host, server.port)
        bng.open(launch=False)
        scenario = Scenario(a.level, "roadlogic_roads")
        scenario.add_vehicle(Vehicle("probe", model="etk800"), pos=tuple(a.spawn))
        scenario.make(bng)
        bng.scenario.load(scenario)
        reply = str(bng.control.queue_lua_command(NODES.format(x=a.x, y=a.y, r=a.radius), response=True)).strip('"')
        nodes = []
        for row in filter(None, reply.split(";")):
            nid, x, y, z, r = row.split(",")
            nodes.append({"id": nid, "x": float(x), "y": float(y), "z": float(z), "radius": float(r)})
        for n in sorted(nodes, key=lambda n: n["x"]):
            print(n)
        fit = None
        if len(nodes) >= 2:
            xy = np.array([[n["x"], n["y"]] for n in nodes])
            centre = xy.mean(axis=0)
            direction = np.linalg.svd(xy - centre)[2][0]
            if direction[0] < 0:
                direction = -direction
            heading = math.degrees(math.atan2(direction[1], direction[0]))
            fit = {"centre": centre.tolist(), "heading_deg": heading}
            print("fitted line through", centre.round(2).tolist(), "heading", round(heading, 3), "degrees")
        with open(os.path.join(HERE, f"roads_{a.level}.json"), "w") as f:
            json.dump({"level": a.level, "near": [a.x, a.y], "nodes": nodes, "fit": fit}, f, indent=1)
    finally:
        try:
            bng.disconnect()
        except Exception:
            pass
        server.stop()


if __name__ == "__main__":
    main()
