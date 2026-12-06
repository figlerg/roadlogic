"""How many verdicts change if the monitor's < and > are strict (CODE_REVIEW.md, S1).

The monitor accepts val1 < val2 + 0.001 for "<", so two cars in one lane satisfy lane(left_of: ...).
This re-monitors the saved Frenetix traces of the benchmark (sim_default) twice, as the code is and with
strict < and >, in a scratch copy, and lists every run whose verdict differs. Nothing in out/ is written.

    python paper_journal/benchmark/strict_check.py [--sim sim_beamng] [exp ...]

Since the fix of S1 (2026-12-07) the code itself is strict, so the two columns agree and the useful
output is the WARNING lines: runs whose verdict under the current monitor differs from the stored one.
"""
import contextlib
import csv
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "monitoring", "syma-arv"), os.path.join(ROOT, "monitoring", "syma")]
from monitoring import Monitor as M  # noqa: E402
from run_benchmark import NEW, PAPER_VANILLA, PAPER_VARIABILITY  # noqa: E402

OUT = os.path.join(HERE, "out")
TRACES = ("LANE.csv", "LONGPOS.csv", "CURRV.csv")


class StrictEvaluator(M.TolerantBooleanEvaluator):
    def d_greater(self, val1, val2):
        return not val1 > val2

    def d_less(self, val1, val2):
        return not val1 < val2


class StrictMonitor(M.TolerantBooleanMonitor):
    def __init__(self, aut):
        super().__init__(aut)
        self.c_evaluator = StrictEvaluator()


def verdict(folder, name):
    """0 when the final location is reached (positive), as aggregate_monitoring_results reads it."""
    with open(os.path.join(folder, name), newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    finals = [c for c in reader.fieldnames if "final=True" in c] or [reader.fieldnames[-1]]
    return min(float(rows[-1][c]) for c in finals) < 1e-3


def check(exp, sim="sim_default"):
    sims = os.path.join(OUT, exp, sim)
    spec = os.path.join(OUT, exp, "in", "spec.osc")
    if not os.path.isdir(sims):
        return None
    with contextlib.redirect_stdout(io.StringIO()):
        plain = M.Monitor.from_osc2_file(spec, ring=M.TolerantBooleanMonitor)
        strict = M.Monitor.from_osc2_file(spec, ring=StrictMonitor)
    flips, n = [], 0
    for run in sorted(os.listdir(sims)):
        src = os.path.join(sims, run)
        if not (run.startswith("scenario_") and all(os.path.exists(os.path.join(src, t)) for t in TRACES)):
            continue
        n += 1
        with tempfile.TemporaryDirectory() as tmp:
            for t in TRACES:
                shutil.copy(os.path.join(src, t), tmp)
            with contextlib.redirect_stdout(io.StringIO()):
                plain.eval_trace(tmp, log_name_override="plain")
                strict.eval_trace(tmp, log_name_override="strict")
            stored = verdict(src, "monitoring_results.csv")
            a, b = verdict(tmp, "plain.csv"), verdict(tmp, "strict.csv")
            if a != stored:
                print(f"  WARNING {exp}/{run}: recomputed verdict differs from the stored one")
            if a != b:
                flips.append(run)
    return {"experiment": exp, "runs": n, "flipped": len(flips), "runs_flipped": flips}


def main(exps, sim):
    rows = [r for r in (check(e, sim) for e in exps) if r]
    for r in rows:
        print(f"{r['experiment']}: {r['flipped']} of {r['runs']} verdicts change")
    with open(os.path.join(HERE, f"strict_check_{sim}.json"), "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    args = sys.argv[1:]
    sim = "sim_default"
    if args[:1] == ["--sim"]:
        sim, args = args[1], args[2:]
    main(args or PAPER_VANILLA + PAPER_VARIABILITY + list(NEW), sim)
