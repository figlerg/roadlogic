"""The CommonRoad half of the new Fig. 8: three runs of Scenario 5 (Overtake + obstacle) with the feedback
strategy, drawn like HSCC's Fig. 8. Plotting only, reads the Frenetix runs.

    python paper_journal/fig08_variability/traces.py

The three plans, from the paper's feedback plan set (path_modes/out_journal_conf40k/rise_exp_005, simulated
in paper_journal/benchmark/out/exp_005_conf40k), one per kind of behaviour the 50 plans show:
  0001  car1 passes the obstacle on the left, ego overtakes on the left too and stays there
        (5 of 50 plans; Frenetix positive but a waypoint skipped, BeamNG negative, the only positive of its kind)
  0007  car1 swerves right around the obstacle and back, ego overtakes on the left and returns
        (34 of 50; positive in Frenetix and BeamNG, no collision)
  0008  car1 waits behind the obstacle, ego overtakes both on the left and returns
        (11 of 50; positive in Frenetix and BeamNG, no collision)
Kinds are the lane sequences of the plans (car1 2-1, 2-3-2 or 2 only). Writes trace_<plan>.pdf/.png here.
Colours and labels as in HSCC: ego 1 purple, car1 2 green, obstacle 3 red (the ids are relabelled in a copy).
"""
import os
import sys
import tempfile
import warnings
import argparse
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "paper_journal", "plots")]
RUNS = os.path.join(ROOT, "paper_journal", "benchmark", "out", "exp_005_conf40k", "sim_default")
PLANS = ["0001", "0007", "0008"]
STEP_EVERY = 10                     # shaded boxes every second, as in HSCC
XLIM = (-5, 90)
# the ids of ego, car1 and the obstacle (planning.id_hash of the names) to 1, 2, 3, and the lanelets as in HSCC
OBSTACLES = {"6645615": "1", "1667330609": "2", "161867879": "3"}
LANELETS = {"3": "13", "2": "12", "1": "11"}


def relabelled(path, folder):
    """A copy of a CommonRoad file with the ids above, so the plot labels and colours match HSCC."""
    tree = ET.parse(path)
    for lanelet in tree.getroot().findall(".//lanelet"):
        lanelet.set("id", LANELETS.get(lanelet.get("id"), lanelet.get("id")))
        for tag in ("adjacentLeft", "adjacentRight", "predecessor", "successor"):
            for ref in lanelet.findall(tag):
                ref.set("ref", LANELETS.get(ref.get("ref"), ref.get("ref")))
    for tag in ("dynamicObstacle", "planningProblem"):
        for element in tree.getroot().findall(f".//{tag}"):
            element.set("id", OBSTACLES.get(element.get("id"), element.get("id")))
    out = os.path.join(folder, os.path.basename(path))
    tree.write(out, encoding="UTF-8", xml_declaration=True)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variant", default="a", help="a: HSCC's dots at the waypoints (trace_<plan>), b: t_1, t_2 labels "
                                                    "(trace_b_<plan>)")
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    import hscc_trace_plot as P
    from commonroad.common.file_reader import XMLFileReader
    from plot_config import latex_fonts
    import matplotlib.pyplot as plt
    plt.rcParams.update({**latex_fonts(), "font.size": 9})
    P.XLIM = XLIM
    P.GOAL_STYLE = "label" if a.variant == "b" else "dot"
    prefix = "trace_b_" if a.variant == "b" else "trace_"
    for plan in PLANS:
        run = os.path.join(RUNS, f"scenario_{plan}", "simulation_00001")
        with tempfile.TemporaryDirectory() as tmp:
            _, problems = XMLFileReader(relabelled(os.path.join(run, "scenario.xml"), tmp)).open()
            executed, _ = XMLFileReader(relabelled(os.path.join(run, "executed_scenario.xml"), tmp)).open()
        last = max(s.time_step for o in executed.obstacles for s in o.prediction.trajectory.state_list)
        out = os.path.join(HERE, f"{prefix}{plan}.pdf")
        P.visualize_the_scenario(executed, problems, out, last, list(range(STEP_EVERY, last, STEP_EVERY)))
        os.system(f"pdftoppm -png -r 200 -singlefile {out} {out[:-4]}")
        print("wrote", out)


if __name__ == "__main__":
    main()
