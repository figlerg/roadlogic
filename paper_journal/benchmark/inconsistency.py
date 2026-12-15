"""RQ3, inconsistency detection: plan every inconsistent spec of the benchmark and record whether the planner
proves that no plan exists, up to which horizon, and how long that took.

    python paper_journal/benchmark/inconsistency.py

As run_benchmark.inconsistent (planning only, imax 20, the default controller), plus the horizon actually
searched: the bound, or less when a scenario-wide duration caps the plan length (Planner._horizon_cap, without
padding). Run it alone on the machine for the times. Writes paper_journal/benchmark/inconsistency.json.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from run_benchmark import INCONSISTENT, SPECS  # noqa: E402

IMAX = 20
OUT = os.path.join(HERE, "inconsistency.json")


def check(name):
    from planning.Planner import Planner
    from planning.asp.generate_plans import NoModelException
    planner = Planner(os.path.join(SPECS, f"{name}.osc"), out_path=tempfile.mkdtemp())
    start = time.time()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            planner.plans(n=1, external_rules=[os.path.join(ROOT, "create_scenarios", "controller.lp")],
                          visualize=False, imax=IMAX)
        outcome = "plan found"
    except NoModelException:
        outcome = "no plan"
    seconds = round(time.time() - start, 1)
    cap = planner._horizon_cap
    horizon = min(IMAX, cap + 1) if cap is not None and not planner.pad_after_goals else IMAX
    return {"outcome": outcome, "unsat": outcome == "no plan", "horizon": horizon, "bound": IMAX, "seconds": seconds}


def main():
    warnings.simplefilter("ignore")
    results = {}
    for name in INCONSISTENT:
        results[name] = check(name)
        print(name, results[name], flush=True)
        with open(OUT, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
