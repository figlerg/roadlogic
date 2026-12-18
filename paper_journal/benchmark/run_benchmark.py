"""Rerun the HSCC paper's benchmark on the current code, plus new examples for the journal version.

Three groups:

  paper          the 14 experiments of experiments_src, with the paper's N, its 100s planning
                 limit for the variability runs, and the paper's own sampled instances, so the
                 comparison is instance for instance. experiments_src itself is only read. The
                 seven vanilla runs use the pure OpenSCENARIO versions in specs_paper/, without the
                 paper's hand-written rule injections.
  new            specifications exercising what is new: keeps, speed, durations on segments.
  inconsistent   specifications that contradict themselves. Success is finding no plan.

Every simulated experiment is planned once and simulated under two settings:

  paper      the HSCC paper's simulation settings on the current code: no speed patch, no speed in
             the goals, cars leave the simulation at their last waypoint
  default    the current defaults: the speed fix (tests/demo.ipynb section 8), and cars keep driving
             2 s after the plan's end

Output goes to paper_journal/benchmark/out/, which git ignores. report.py turns it into tables.

    source venv/bin/activate
    python paper_journal/benchmark/run_benchmark.py                 # everything, hours
    python paper_journal/benchmark/run_benchmark.py --only exp_007 keep_scenario_scope
    python paper_journal/benchmark/run_benchmark.py --only archive/one_of_nested   # an example the paper does not show
    python paper_journal/benchmark/run_benchmark.py --workers 3 --sim-jobs 3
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
import traceback
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
# ROADLOGIC_BENCH_OUT and ROADLOGIC_VARIABILITY_TIME_LIMIT (seconds per instance, the paper used 100) are for
# side runs such as paper_journal/overnight_exp004b.sh, the benchmark itself uses the defaults
OUT = os.environ.get("ROADLOGIC_BENCH_OUT", os.path.join(HERE, "out"))
VARIABILITY_TIME_LIMIT = os.environ.get("ROADLOGIC_VARIABILITY_TIME_LIMIT", "100")
SPECS = os.environ.get("ROADLOGIC_BENCH_SPECS", os.path.join(HERE, "specs"))   # variants of the new examples
# The paper's seven specs in pure OpenSCENARIO: what the paper did with hand-written ASP (car1's lane in
# exp_004, the static obstacle in exp_005 and exp_007) is written with keep and start modifiers here, so
# the vanilla runs need no rule injection. check_specs_paper.py compares them with the originals.
SPECS_PAPER = os.path.join(HERE, "specs_paper")
CR_SCENARIO = os.path.join(ROOT, "cr_scenarios", "threelanes.xml")
PYTHON = sys.executable

PAPER_VANILLA = [f"exp_00{i}" for i in range(1, 8)]
PAPER_VARIABILITY = [f"exp_00{i}_b" for i in range(1, 8)]
# variability experiments whose spec has a fix for the journal version, see the spec's header
# the refined strategy of the new examples (<name>_b) samples from these instances, the set six of HSCC's seven
# scenarios share, without their placement of car1
NEW_SAMPLES = "exp_001_b"
# HSCC scenarios whose pure spec places the vehicle the samples place (exp_007: the obstacle standing at 20 m, the
# samples put it at init_distance and moving), so on the pure specs the samples' placement is dropped
PLACED_BY_SPEC = {"exp_007_b"}
SPEC_FIXES = {"exp_001_b": os.path.join(SPECS_PAPER, "exp_001.osc")}

# name: what it shows. The paper's new examples (Fig. 7, Table 1), the running example among them
NEW = {
    "keep_duration_phase": "the overtake with car1 kept in lane 2, 3 to 20 s in all and phase B 3 to 10 s: the running example, Listing 2",
    "keep_phase_scope": "car1 changes lane, then keeps lane 2 for its second segment only",
    "keep_relational_distance": "a keep on the gap between two cars, through space_gap",
    "speed_relative": "ego faster than car1 at the end of a segment",
    "duration_nested": "durations on a parallel inside a serial, at two levels",
    "one_of_nested": "a choice: left in one segment, or right and keep that lane; both are planned",
    "one_of_first_impossible": "a choice whose first alternative is impossible: only planning every path finds a plan",
}
# examples the paper does not show, not in the default run: --only archive/<name> plans specs/archive/<name>.osc
# into out/archive/<name>
ARCHIVE = {
    "keep_scenario_scope": "the overtake, while car1 keeps its lane for the whole scenario",
    "keep_lane_modifier": "the keep_lane() shorthand on car1 during the overtake",
    "keep_lane_change_from_rest": "lane 1 for one segment, lane 2 for the next, windows that tile the plan",
    "speed_reach_target": "from rest, reach 8 m/s by the end of a 3 to 6 s segment",
    "speed_rampup_then_hold_timed": "reach 6 m/s within 2 to 4 s, then hold it for 3 to 6 s",
    "duration_invocation": "durations on two invocations, one starting mid-scenario",
    "keep_speed_modifier": "the keep_speed() shorthand: reach 5 m/s, then hold it for 3 to 5 s",
    "speed_rampup_then_hold": "reach 6 m/s, then hold it: needs the speed fix in simulation",
}
INCONSISTENT = {
    "keep_inconsistent_direct": "two lane keeps on one car",
    "keep_inconsistent_parallel": "conflicting keeps on parallel branches",
    "keep_inconsistent_nonlocal": "impossible only through the interplay over time",
    "duration_conflict_unsat": "two segments of at least 3 s inside 5 s",
}
NEW_N = 10
CONFIGS = {
    "paper": {"ROADLOGIC_VELOCITY_PATCH": "0", "ROADLOGIC_GOAL_VELOCITY": "0", "ROADLOGIC_FINAL_SLACK": "0"},
    "default": {},
}
# ROADLOGIC_REFINED_PURE=1 plans the refined strategy's sampled instances on specs_paper/exp_00k.osc, the specs of the
# base and feedback runs, instead of HSCC's specs with their hand-written ASP (experiments_src/exp_00k_b/in)
REFINED_PURE = os.environ.get("ROADLOGIC_REFINED_PURE", "0") == "1"
# ROADLOGIC_BENCH_PLAN_ONLY=1 stops the variability experiments after planning, for timing reruns of the planner
PLAN_ONLY = os.environ.get("ROADLOGIC_BENCH_PLAN_ONLY", "0") == "1"
# ROADLOGIC_BENCH_CONFIGS=default simulates under that setting only, for side runs such as timing reruns
if os.environ.get("ROADLOGIC_BENCH_CONFIGS"):
    CONFIGS = {k: v for k, v in CONFIGS.items() if k in os.environ["ROADLOGIC_BENCH_CONFIGS"].split(",")}


def environment(extra=None):
    env = dict(os.environ)
    extra_path = os.pathsep.join([ROOT, os.path.join(ROOT, "monitoring", "syma-arv"),
                                  os.path.join(ROOT, "monitoring", "syma")])
    env["PYTHONPATH"] = env.get("PYTHONPATH", "") + os.pathsep + extra_path
    env.update(extra or {})
    return env


def run(cmd, log, extra_env=None):
    """Run one step, append its output to log, return (ok, seconds)."""
    start = time.time()
    with open(log, "a") as f:
        f.write(f"\n$ {' '.join(cmd)}\n")
        f.flush()
        done = subprocess.run(cmd, cwd=ROOT, env=environment(extra_env), stdout=f, stderr=subprocess.STDOUT)
    return done.returncode == 0, round(time.time() - start, 1)


def prepare(name, spec, rule_injection=None):
    folder = os.path.join(OUT, name)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(os.path.join(folder, "in"))
    shutil.copy(spec, os.path.join(folder, "in", "spec.osc"))
    if rule_injection and os.path.exists(rule_injection):
        shutil.copy(rule_injection, os.path.join(folder, "in", "rule_injection.lp"))
    else:
        open(os.path.join(folder, "in", "rule_injection.lp"), "w").close()
    return folder


def simulate(folder, scenarios, config, sim_jobs, log, blueprint=None):
    """Simulate every scenario in a folder under one setting, then compute metrics and verdicts."""
    sims = os.path.join(folder, f"sim_{config}")
    spec = os.path.join(folder, "in", "spec.osc")
    env = CONFIGS[config]
    times = {}
    steps = [
        ("simulate", ["make", f"-j{sim_jobs}", "execute-all-scenarios",
                      f"SCENARIOS_FOLDER={scenarios}", f"OUTPUT_FOLDER={sims}"]),
        ("metrics", ["make", f"-j{sim_jobs}", "compute-selected-metrics-for-all-scenarios",
                     f"SCENARIOS_FOLDER={scenarios}", f"OUTPUT_FOLDER={sims}",
                     "selected_metrics=LANE LONGPOS CURRV"]),
        ("monitor", ["make", "-k", f"-j{sim_jobs}", "generate-summary", f"SCENARIOS_FOLDER={scenarios}",
                     f"OUTPUT_FOLDER={sims}", f"OSC_FILE={spec}"]
                    + ([f"BLUEPRINT_FOLDER={blueprint}"] if blueprint else [])),
    ]
    for label, cmd in steps:
        ok, seconds = run(cmd, log, env)
        times[f"{config}_{label}"] = seconds
        if not ok:
            times[f"{config}_{label}_failed"] = True
    return times


def scenarios_for(folder, config, log):
    """The scenario folder for a setting. Planning maps the plans with the defaults, any other setting
    needs them mapped again."""
    if config == "default":
        return os.path.join(folder, "cr_scenarios"), {}
    target = os.path.join(folder, f"cr_scenarios_{config}")
    ok, seconds = run([PYTHON, os.path.join(HERE, "remap.py"), "--exp-out", folder,
                       "--osc-file", os.path.join(folder, "in", "spec.osc"), "--target", target],
                      log, CONFIGS[config])
    return target, {f"{config}_remap": seconds}


def vanilla(name, spec, rule_injection, n, sim_jobs):
    folder = prepare(name, spec, rule_injection)
    log = os.path.join(folder, "log.txt")
    ok, seconds = run([PYTHON, "create_scenarios/create_plan_scenarios.py", "--osc-file",
                       os.path.join(folder, "in", "spec.osc"), "--n", str(n), "--output-folder", folder,
                       "--cr-scenario", CR_SCENARIO, "--step-length", "60", "--rule-injection",
                       os.path.join(folder, "in", "rule_injection.lp")], log)
    times = {"plan": seconds, "plan_failed": not ok}
    if ok and glob.glob(os.path.join(folder, "cr_scenarios", "*.xml")):
        for config in CONFIGS:
            scenarios, t = scenarios_for(folder, config, log)
            times.update(t)
            times.update(simulate(folder, scenarios, config, sim_jobs, log))
    return times


def variability(name, sim_jobs):
    new = name[:-2] in NEW    # a new example: HSCC's shared samples on its own spec
    source = os.path.join(ROOT, "experiments_src", NEW_SAMPLES if new else name)
    # a spec fixed for the journal version (specs_paper/exp_001.osc) replaces the paper's, which is the same file otherwise
    spec = SPEC_FIXES.get(name, os.path.join(source, "in", "spec.osc"))
    injection = os.path.join(source, "in", "rule_injection.lp")
    if REFINED_PURE:    # the pure OpenSCENARIO spec of the base and feedback runs, no hand-written ASP
        spec, injection = os.path.join(SPECS_PAPER, f"{name[:7]}.osc"), None
    if new:
        spec, injection = os.path.join(SPECS, f"{name[:-2]}.osc"), None
    folder = prepare(name, spec, injection)
    log = os.path.join(folder, "log.txt")
    # the paper's own sampled instances, so the comparison is instance for instance
    shutil.copytree(os.path.join(source, "out", "partitions"), os.path.join(folder, "partitions"))
    if new or (REFINED_PURE and name in PLACED_BY_SPEC):   # the spec places the vehicles, the samples' placement is dropped
        # for a new example the sampled initial distance stays, as the gap between its two vehicles (every new spec
        # allows 10 to 20 m, the samples are 11 to 18 m), a spec with one vehicle has no pair and keeps the rest
        gap = ":- init(state(A,loc(SA,_),_)), init(state(B,loc(SB,_),_)), A < B, |SA - SB| != init_distance.\n"
        for f in glob.glob(os.path.join(folder, "partitions", "*.lp")):
            lines = open(f).read().splitlines(keepends=True)
            open(f, "w").write("".join(gap if l.startswith("init(") and new else l for l in lines
                                       if new or not l.startswith("init(")))
    ok, seconds = run([PYTHON, "create_scenarios/variability_experiments.py", "--output-folder", folder,
                       "--input-folder", os.path.join(folder, "partitions"), "--osc-file",
                       os.path.join(folder, "in", "spec.osc"), "--cr-scenario", CR_SCENARIO,
                       "--rule-injection", os.path.join(folder, "in", "rule_injection.lp"),
                       "--time-limit", VARIABILITY_TIME_LIMIT], log)
    times = {"plan": seconds, "plan_failed": not ok}
    if glob.glob(os.path.join(folder, "cr_scenarios", "*.xml")) and not PLAN_ONLY:
        for config in CONFIGS:
            scenarios, t = scenarios_for(folder, config, log)
            times.update(t)
            times.update(simulate(folder, scenarios, config, sim_jobs, log,
                                  blueprint=os.path.join(folder, "aux_asp")))
    return times


def inconsistent(name, imax=20):
    """Planning only: an inconsistent specification must come back with no plan."""
    sys.path[:0] = [ROOT]
    from planning.Planner import Planner
    from planning.asp.generate_plans import NoModelException
    folder = prepare(name, os.path.join(SPECS, f"{name}.osc"))
    controller = os.path.join(ROOT, "create_scenarios", "controller.lp")
    start = time.time()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            Planner(os.path.join(folder, "in", "spec.osc"), out_path=folder).plans(
                n=1, external_rules=[controller], visualize=False, imax=imax)
            outcome = "plan found"
        except NoModelException:
            outcome = "no plan"
    return {"plan": round(time.time() - start, 1), "outcome": outcome, "imax": imax}


def run_one(name, sim_jobs):
    started = time.time()
    try:
        if name in PAPER_VANILLA:
            times = vanilla(name, os.path.join(SPECS_PAPER, f"{name}.osc"), None,
                            10, sim_jobs)
        elif name in PAPER_VARIABILITY or (name.endswith("_b") and name[:-2] in NEW):
            times = variability(name, sim_jobs)
        elif name in NEW:
            times = vanilla(name, os.path.join(SPECS, f"{name}.osc"), None, NEW_N, sim_jobs)
        elif name.startswith("archive/") and name[8:] in ARCHIVE:     # out/archive/<name>
            times = vanilla(name, os.path.join(SPECS, f"{name}.osc"), None, NEW_N, sim_jobs)
        else:
            times = inconsistent(name)
    except Exception:
        times = {"error": traceback.format_exc()[-2000:]}
    times["total"] = round(time.time() - started, 1)
    os.makedirs(os.path.join(OUT, name), exist_ok=True)
    with open(os.path.join(OUT, name, "times.json"), "w") as f:
        json.dump(times, f, indent=1)
    return name, times


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="experiment names to run")
    ap.add_argument("--workers", type=int, default=3, help="experiments run at the same time")
    ap.add_argument("--sim-jobs", type=int, default=3, help="simulations at the same time per experiment")
    ap.add_argument("--skip-done", action="store_true", help="skip experiments that already have a times.json")
    args = ap.parse_args()

    # the slow ones first, so they do not end up last on their own
    everything = (["exp_004_b", "exp_004", "exp_005_b", "exp_002_b", "exp_003_b"]
                  + [e for e in PAPER_VARIABILITY + PAPER_VANILLA if e not in ("exp_004_b", "exp_004", "exp_005_b", "exp_002_b", "exp_003_b")]
                  + list(NEW))
    names = [n for n in everything + list(INCONSISTENT) if not args.only or n in args.only]
    names += [n for n in args.only or [] if n.startswith("archive/") or (n.endswith("_b") and n[:-2] in NEW)]
    if args.skip_done:
        names = [n for n in names if not os.path.exists(os.path.join(OUT, n, "times.json"))]
    os.makedirs(OUT, exist_ok=True)

    for name in [n for n in names if n in INCONSISTENT]:
        print(name, run_one(name, args.sim_jobs)[1], flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_one, n, args.sim_jobs) for n in names if n not in INCONSISTENT]
        for future in as_completed(futures):
            name, times = future.result()
            print(f"{time.strftime('%H:%M')} {name} done: {json.dumps(times)[:300]}", flush=True)


if __name__ == "__main__":
    main()
