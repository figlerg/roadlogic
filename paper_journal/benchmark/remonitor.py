"""Monitor saved runs again with the current monitor, in place, and write their summaries again.

    python paper_journal/benchmark/remonitor.py [--out DIR] [--tag before_s1fix] [exp ...]

For every experiment in out/ (or --out) and every simulation folder in it (sim_default, sim_paper,
sim_beamng), each run's monitoring_results.csv is computed again from its saved traces (LANE.csv,
LONGPOS.csv, CURRV.csv), then summary_log.json is written again as the benchmark writes it: with the
blueprint aux_asp for the variability experiments simulated by Frenetix, with the paper's settings for
sim_paper. The old summary is kept as summary_log.json.<tag>. Simulations are not run again.
Prints every experiment whose positive, successful or total count changed.
"""
import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "monitoring", "syma-arv"), os.path.join(ROOT, "monitoring", "syma")]
from run_benchmark import CONFIGS, environment  # noqa: E402

TRACES = ("LANE.csv", "LONGPOS.csv", "CURRV.csv")
SIMS = {"sim_default": "default", "sim_paper": "paper", "sim_beamng": "default"}


def counts(summary):
    if not os.path.exists(summary):
        return None
    s = json.load(open(summary))
    return s["num_positive_traces"], s["successful_runs"], s["total_runs"]


def remonitor(exp_dir, sim, tag):
    from monitoring.Monitor import Monitor, TolerantBooleanMonitor
    folder = os.path.join(exp_dir, sim)
    summary = os.path.join(folder, "summary_log.json")
    if not os.path.exists(summary):
        return None
    with contextlib.redirect_stdout(io.StringIO()):
        mon = Monitor.from_osc2_file(os.path.join(exp_dir, "in", "spec.osc"), ring=TolerantBooleanMonitor)
    for run in sorted(os.listdir(folder)):
        path = os.path.join(folder, run)
        if run.startswith("scenario_") and all(os.path.exists(os.path.join(path, t)) for t in TRACES):
            with contextlib.redirect_stdout(io.StringIO()):
                mon.eval_trace(path)
    backup = f"{summary}.{tag}"
    if not os.path.exists(backup):
        shutil.copy(summary, backup)
    before = counts(backup)
    blueprint = os.path.join(exp_dir, "aux_asp")
    cmd = [sys.executable, os.path.join(ROOT, "monitoring", "aggregate_monitoring_results.py"), folder]
    if sim != "sim_beamng" and os.path.isdir(blueprint):
        cmd.append(blueprint)
    subprocess.run(cmd, cwd=ROOT, env=environment(CONFIGS[SIMS[sim]]), stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=True)
    return before, counts(summary)


def main(out, tag, exps):
    changed = []
    for exp in exps or sorted(os.listdir(out)):
        exp_dir = os.path.join(out, exp)
        if not os.path.isdir(os.path.join(exp_dir, "in")):
            continue
        for sim in SIMS:
            r = remonitor(exp_dir, sim, tag)
            if r and r[0] != r[1]:
                changed.append((exp, sim, r[0], r[1]))
                print(f"{exp} {sim}: positive/successful/total {r[0]} -> {r[1]}")
    print(f"{len(changed)} summaries changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(HERE, "out"))
    p.add_argument("--tag", default="before_s1fix")
    p.add_argument("exps", nargs="*")
    a = p.parse_args()
    main(a.out, a.tag, a.exps)
