"""The variability benchmark with rise0.7 instead of HSCC's restarts: the same seven specs, 50 plans each
from one open solver (paper_journal/path_modes/run_journal_rise.sh), simulated and monitored like the other
experiments, with the default settings.

    python paper_journal/benchmark/run_rise.py [--only exp_006 ...] [--per-exp N]

For exp_00k the plans come from <--plans>/rise_exp_00k/*.pkl (default path_modes/out_journal) and the spec from
out/exp_00k/in (the spec the plans were made with). Writes out/exp_00k_rise/ in the layout of the other
experiments (serialized_models, cr_scenarios, sim_default, times.json), so report.py, paper_tables.py,
run_beamng.py and the figures read it as they read the rest. "plan" in times.json is rise0.7's planning time
from its result file. Nothing is planned again.
"""
import argparse
import glob
import json
import os
import shutil

from run_benchmark import OUT, PYTHON, ROOT, prepare, run, simulate

RISE = os.path.join(ROOT, "paper_journal", "path_modes", "out_journal")
EXPS = [f"exp_00{i}" for i in range(1, 8)]


def run_rise(exp, per_exp, sim_jobs, plans_dir=RISE, cr_scenario=None, suffix="rise"):
    plans = sorted(glob.glob(os.path.join(plans_dir, f"rise_{exp}", "*.pkl")))[:per_exp]
    source = os.path.join(OUT, exp, "in")
    name = f"{exp}_{suffix}"
    folder = prepare(name, os.path.join(source, "spec.osc"), os.path.join(source, "rule_injection.lp"))
    log = os.path.join(folder, "log.txt")
    os.makedirs(os.path.join(folder, "serialized_models"))
    for p in plans:
        shutil.copy(p, os.path.join(folder, "serialized_models"))
    result = json.load(open(os.path.join(plans_dir, f"rise_{exp}.json")))
    times = {"plan": result["seconds"], "plans": len(plans), "mean_similarity": result["mean_similarity"]}
    ok, times["map"] = run([PYTHON, os.path.join(os.path.dirname(__file__), "remap.py"), "--exp-out", folder,
                            "--osc-file", os.path.join(folder, "in", "spec.osc"),
                            "--target", os.path.join(folder, "cr_scenarios")]
                           + (["--cr-scenario", cr_scenario] if cr_scenario else []), log)
    if ok:
        times.update(simulate(folder, os.path.join(folder, "cr_scenarios"), "default", sim_jobs, log))
    with open(os.path.join(folder, "times.json"), "w") as f:
        json.dump(times, f, indent=1)
    return times


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", default=EXPS)
    ap.add_argument("--per-exp", type=int, default=50, help="the first N plans of each, in the order found")
    ap.add_argument("--sim-jobs", type=int, default=6)
    ap.add_argument("--plans", default=RISE, help="folder with rise_exp_00k/*.pkl and rise_exp_00k.json")
    ap.add_argument("--cr-scenario", help="road map, default cr_scenarios/threelanes.xml. Plans without a horizon "
                                          "limit can drive past its end, use threelanes_long.xml for those")
    ap.add_argument("--suffix", default="rise", help="writes out/exp_00k_<suffix>, e.g. conf40k for a second plan set")
    a = ap.parse_args()
    for exp in a.only:
        t = run_rise(exp, a.per_exp, a.sim_jobs, a.plans, a.cr_scenario, a.suffix)
        s = os.path.join(OUT, f"{exp}_{a.suffix}", "sim_default", "summary_log.json")
        v = json.load(open(s)) if os.path.exists(s) else None
        print(exp, f"{v['num_positive_traces']}/{v['successful_runs']}" if v else "no summary", t)


if __name__ == "__main__":
    main()
