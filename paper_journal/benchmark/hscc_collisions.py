"""The current collision check (monitoring/collisions.py) on the HSCC paper's own runs.

    python paper_journal/benchmark/hscc_collisions.py

Reads experiments_src/<exp>/out/cr_simulations/scenario_*/simulation_*/executed_scenario.xml (only read,
the HSCC results stay untouched) and writes paper_journal/benchmark/hscc_collisions.json:
{exp: {run name: {"car_a/car_b": first time [s]}}} for the runs in which two cars overlap. The run names are
the ones in the HSCC summary_log.json. HSCC had no collision check, so these were never reported.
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

EXPS = [f"exp_00{i}" for i in range(1, 8)] + [f"exp_00{i}_b" for i in range(1, 8)]
OUT = os.path.join(HERE, "hscc_collisions.json")


def one(folder):
    return os.path.basename(folder), run_collisions(folder)


def check(exp):
    folders = sorted(glob.glob(os.path.join(ROOT, "experiments_src", exp, "out", "cr_simulations", "scenario_*")))
    with ProcessPoolExecutor(max_workers=4) as pool:
        found = dict(pool.map(one, folders))
    return {name: c for name, c in found.items() if c}, len(folders)


if __name__ == "__main__":
    result = {}
    for exp in EXPS:
        found, n = check(exp)
        result[exp] = found
        print(f"{exp}: {len(found)} of {n} runs with a collision", flush=True)
    with open(OUT, "w") as f:
        json.dump(result, f, indent=1)
    print("wrote", OUT)
