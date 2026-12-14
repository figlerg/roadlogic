"""Monitor the stored traces of every spec with a keep again, after the monitor change of 2026-12-14 (no keep
guard on transitions into the final location, Monitor.guards_for_transition). Nothing is planned or
simulated again: per run only monitoring_results.csv is removed and the makefile's summary step recomputes it.

    python paper_journal/benchmark/remonitor_keep.py [--jobs 6]

Covers sim_default (Frenetix) and sim_beamng of every folder in benchmark/out and tuning/C/out whose
in/spec.osc contains a keep (or keep_lane(), keep_speed()), except the old *_uncapped runs. Before the first
change each summary is kept as summary_log_before_finfix.json. Writes remonitor_keep.json: per folder and
simulator the runs whose verdict changed.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from run_benchmark import environment  # noqa: E402

FOLDERS = [os.path.join(HERE, "out"), os.path.join(ROOT, "paper_journal", "tuning", "C", "out")]
BEFORE = "summary_log_before_finfix.json"
OUT = os.path.join(HERE, "remonitor_keep.json")


def with_keep(folder):
    spec = os.path.join(folder, "in", "spec.osc")
    return os.path.exists(spec) and "keep" in open(spec).read() and not folder.endswith("_uncapped")


def remonitor(folder, sim, jobs):
    out = os.path.join(folder, sim)
    summary = os.path.join(out, "summary_log.json")
    if not os.path.exists(summary):
        return None
    if not os.path.exists(os.path.join(out, BEFORE)):
        shutil.copy(summary, os.path.join(out, BEFORE))
    for f in glob.glob(os.path.join(out, "scenario_*", "monitoring_results.csv")):
        os.remove(f)
    scenarios = os.path.join(out, "_scenarios") if sim == "sim_beamng" else os.path.join(folder, "cr_scenarios")
    cmd = ["make", "-s", "-k", f"-j{jobs}", "generate-summary", f"SCENARIOS_FOLDER={scenarios}",
           f"OUTPUT_FOLDER={out}", f"OSC_FILE={os.path.join(folder, 'in', 'spec.osc')}"]
    if os.path.isdir(os.path.join(folder, "aux_asp")):
        cmd.append(f"BLUEPRINT_FOLDER={os.path.join(folder, 'aux_asp')}")
    subprocess.run(cmd, cwd=ROOT, env=environment(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    before = json.load(open(os.path.join(out, BEFORE)))
    after = json.load(open(summary)) if os.path.exists(summary) else {}
    pos_b, pos_a = set(before.get("positive traces", [])), set(after.get("positive traces", []))
    return {"positive_before": len(pos_b), "positive_after": len(pos_a), "runs": after.get("total_runs"),
            "to_positive": sorted(pos_a - pos_b), "to_negative": sorted(pos_b - pos_a)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    report = {}
    for base in FOLDERS:
        for folder in sorted(glob.glob(os.path.join(base, "*"))):
            if not with_keep(folder):
                continue
            for sim in ("sim_default", "sim_beamng"):
                r = remonitor(folder, sim, a.jobs)
                if r is None:
                    continue
                name = os.path.relpath(folder, ROOT)
                report.setdefault(name, {})[sim] = r
                print(name, sim, f"{r['positive_before']} -> {r['positive_after']} of {r['runs']}",
                      "to positive:", r["to_positive"], "to negative:", r["to_negative"], flush=True)
                with open(OUT, "w") as f:
                    json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
