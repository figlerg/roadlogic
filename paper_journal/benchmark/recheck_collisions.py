"""Redo the collision check in saved CommonRoad (Frenetix) summaries, nothing else.

    python paper_journal/benchmark/recheck_collisions.py [OUT_FOLDER ...]

For every <OUT_FOLDER>/<exp>/sim_default/summary_log.json this runs the current check (monitoring/collisions.py,
the car size stored in each scenario) on the saved executed scenarios and rewrites the fields "collisions",
"positive collided traces" and "num_positive_collided". Verdicts, costs and skipped waypoints stay as they are.
Default folders: benchmark/out and tuning/C/out.
"""
import glob
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from monitoring.aggregate_monitoring_results import run_collisions  # noqa: E402

DEFAULT = [os.path.join(ROOT, "paper_journal", "benchmark", "out"), os.path.join(ROOT, "paper_journal", "tuning", "C", "out")]


def one(folder):
    return os.path.basename(folder), run_collisions(folder)


def recheck(summary_path, pool):
    log = json.load(open(summary_path))
    sim = os.path.dirname(summary_path)
    names = list(log.get("costs", {}))
    found = {name: c for name, c in pool.map(one, [os.path.join(sim, n) for n in names]) if c}
    before = log.get("num_positive_collided")
    log["collisions"] = found
    log["positive collided traces"] = [n for n in log["positive traces"] if n in found]
    log["num_positive_collided"] = len(log["positive collided traces"])
    with open(summary_path, "w") as f:
        json.dump(log, f, indent=2)
    return before, log["num_positive_collided"], len(found), len(names)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        for base in sys.argv[1:] or DEFAULT:
            for path in sorted(glob.glob(os.path.join(base, "*", "sim_default", "summary_log.json"))):
                before, after, any_verdict, n = recheck(path, pool)
                print(f"{os.path.relpath(path, ROOT)}: positive collided {before} -> {after}, "
                      f"any verdict {any_verdict}/{n}", flush=True)
