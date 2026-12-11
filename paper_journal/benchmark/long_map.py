"""Write cr_scenarios/threelanes_long.xml: threelanes.xml with every lane continued straight to x = 250.

threelanes.xml ends at x = 100, which is enough for plans with a bounded horizon. The diverse plans
without a horizon limit drive further, up to segment 156 in exp_004. The first 100 m are unchanged,
so any plan that fits the short map maps to the same scenario on this one.

    python paper_journal/benchmark/long_map.py
"""
import os
import sys
import warnings

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "cr_scenarios", "threelanes.xml")
TARGET = os.path.join(ROOT, "cr_scenarios", "threelanes_long.xml")
END_X = 250.0
STEP = 5.0


def extend(vertices, end_x=END_X, step=STEP):
    """The polyline continued along the x axis from its last vertex to end_x."""
    last = vertices[-1]
    xs = np.arange(last[0] + step, end_x + step / 2, step)
    return np.vstack([vertices, np.column_stack([xs, np.full_like(xs, last[1])])])


def main():
    warnings.simplefilter("ignore")
    from commonroad.common.file_reader import CommonRoadFileReader
    from commonroad.common.file_writer import CommonRoadFileWriter, OverwriteExistingFile
    from commonroad.scenario.lanelet import Lanelet

    scenario, problems = CommonRoadFileReader(SOURCE).open()
    network = scenario.lanelet_network
    # Build every new lanelet before removing any, since removing one clears its neighbours' links.
    new_lanelets = []
    for old in list(network.lanelets):
        assert np.allclose(old.center_vertices[-1, 1], old.center_vertices[-2, 1]), "expects a straight end"
        new_lanelets.append(Lanelet(extend(old.left_vertices), extend(old.center_vertices), extend(old.right_vertices),
                      old.lanelet_id, predecessor=old.predecessor, successor=old.successor,
                      adjacent_left=old.adj_left, adjacent_left_same_direction=old.adj_left_same_direction,
                      adjacent_right=old.adj_right, adjacent_right_same_direction=old.adj_right_same_direction,
                      line_marking_left_vertices=old.line_marking_left_vertices,
                      line_marking_right_vertices=old.line_marking_right_vertices,
                      lanelet_type=old.lanelet_type))
    for new in new_lanelets:
        network.remove_lanelet(new.lanelet_id)
    for new in new_lanelets:
        network.add_lanelet(new)
    CommonRoadFileWriter(scenario, problems, scenario.author if hasattr(scenario, "author") else "",
                         "", "", "").write_to_file(TARGET, OverwriteExistingFile.ALWAYS)
    print(f"wrote {TARGET}")


if __name__ == "__main__":
    sys.exit(main())
