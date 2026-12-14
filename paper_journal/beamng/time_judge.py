"""The instrumentation and monitoring times of the BeamNG runs, which run_beamng.py did not record (it times
only the drive in BeamNG). Repeats both steps on a copy of each experiment's BeamNG traces, so nothing in
sim_beamng/ changes and BeamNG is not started.

    python paper_journal/beamng/time_judge.py [--jobs 3] [experiment folder ...]

Steps and settings as in run_benchmark.simulate for Frenetix: the makefile's metrics (LANE LONGPOS CURRV) and
summary, with -j JOBS. Checks that the copy gets the same verdicts as the original run. Writes
paper_journal/beamng/judge_times.json: {experiment: {"metrics": s, "monitor": s, "same_verdicts": bool}},
merged with what is there.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_beamng import ROOT, env  # noqa: E402

BENCH = os.path.join(ROOT, "paper_journal", "benchmark", "out")
TUNED = os.path.join(ROOT, "paper_journal", "tuning", "C", "out")
OUT = os.path.join(HERE, "judge_times.json")
DEFAULT = ([os.path.join(BENCH, f"exp_00{i}{s}") for s in ("", "_b", "_conf40k") for i in range(1, 8)]
           + [os.path.join(BENCH, e) for e in ("keep_scenario_scope", "keep_relational_distance", "speed_relative",
                                                "duration_nested", "one_of_first_impossible")]
           + [os.path.join(TUNED, e) for e in ("keep_phase_scope", "keep_lane_modifier")])
TRACE_FILES = ("executed_scenario.xml", "beamng_trace.json")


def copy_traces(src, dst):
    """Only what the simulation wrote, so the metrics and the summary are computed anew."""
    for f in glob.glob(os.path.join(src, "scenario_*", "simulation_00001", "*")):
        if os.path.basename(f) in TRACE_FILES:
            target = os.path.join(dst, os.path.relpath(f, src))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy(f, target)


def judge_timed(exp, jobs):
    src = os.path.join(exp, "sim_beamng")
    original = json.load(open(os.path.join(src, "summary_log.json")))
    with tempfile.TemporaryDirectory() as tmp:
        out, chosen = os.path.join(tmp, "sim_beamng"), os.path.join(tmp, "_scenarios")
        copy_traces(src, out)
        os.makedirs(chosen)
        # the monitor checks each run against its plan, found next to the output folder
        os.symlink(os.path.abspath(os.path.join(exp, "serialized_models")), os.path.join(tmp, "serialized_models"))
        for d in glob.glob(os.path.join(out, "scenario_*")):
            name = os.path.basename(d)
            os.symlink(os.path.abspath(os.path.join(exp, "cr_scenarios", f"{name}.xml")), os.path.join(chosen, f"{name}.xml"))
        common = [f"SCENARIOS_FOLDER={chosen}", f"OUTPUT_FOLDER={out}"]
        quiet = dict(cwd=ROOT, env=env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        times = {}
        for label, cmd in (("metrics", ["make", "-s", "-k", f"-j{jobs}", "compute-selected-metrics-for-all-scenarios",
                                        "selected_metrics=LANE LONGPOS CURRV"]),
                           ("monitor", ["make", "-s", "-k", f"-j{jobs}", "generate-summary",
                                        f"OSC_FILE={os.path.join(exp, 'in', 'spec.osc')}"])):
            t = time.time()
            subprocess.run(cmd + common, **quiet)
            times[label] = round(time.time() - t, 1)
        summary = os.path.join(out, "summary_log.json")
        again = json.load(open(summary)) if os.path.exists(summary) else {}
    times["same_verdicts"] = (sorted(again.get("positive traces", [])) == sorted(original["positive traces"])
                              and sorted(again.get("negative traces", [])) == sorted(original["negative traces"]))
    return times


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("experiments", nargs="*", default=DEFAULT)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    results = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for exp in a.experiments:
        if not os.path.exists(os.path.join(exp, "sim_beamng", "summary_log.json")):
            print("skipped", exp, "(no BeamNG summary)", flush=True)
            continue
        results[os.path.basename(exp)] = judge_timed(exp, a.jobs)
        print(os.path.basename(exp), results[os.path.basename(exp)], flush=True)
        with open(OUT, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
