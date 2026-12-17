"""Per-run outcome counts for the paper's result figures, from saved summary logs only.

    python paper_journal/plots/results_data.py

Writes paper_journal/plots/result_bars/results.json, read by results_figs.py. Each bar counts the
requested runs as clean positive, positive with a skipped waypoint, positive with a collision, and
rejected by the monitor, and not planned (no plan exists, or planning timed out). A positive run with both a collision and a skipped
waypoint counts as a collision. Skipped waypoints are only detected for Frenetix. HSCC's runs got the
collision check afterwards (benchmark/hscc_collisions.py), skipped waypoints were not recorded for them.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BENCH = os.path.join(ROOT, "paper_journal", "benchmark", "out")
TUNED = os.path.join(ROOT, "paper_journal", "tuning", "C", "out")
HSCC = os.path.join(ROOT, "experiments_src")
OUT = os.path.join(HERE, "result_bars")
sys.path[:0] = [os.path.join(ROOT, "paper_journal", "benchmark")]
import report as R  # noqa: E402

OLD = ["exp_001", "exp_002", "exp_003", "exp_004", "exp_005", "exp_006", "exp_007"]
# the selection in section B of tests/demo.ipynb, with the round C specs where they are used
sys.path.insert(0, HERE)
from plot_config import NEW_EXAMPLES, REFINED_PURE, TUNED_EXAMPLES  # noqa: E402
NEW = [(name, TUNED if name in TUNED_EXAMPLES else BENCH) for name, _ in NEW_EXAMPLES]
REFINED = os.path.join(ROOT, "paper_journal", "benchmark", REFINED_PURE)


def refined_base(exp):
    """Where the refined runs of exp (exp_00k_b) are: the pure specs once simulated there, else the HSCC specs."""
    return REFINED if os.path.exists(os.path.join(REFINED, exp, "sim_default", "summary_log.json")) else BENCH
VARIABILITY = [f"{e}_b" for e in OLD]


def counts(log_path, requested, crashed=None):
    """One bar from a summary_log.json, or None if there is none. crashed: run names with a collision,
    for runs whose summary predates the collision check (HSCC)."""
    if not os.path.exists(log_path):
        return None
    log = json.load(open(log_path))
    pos = set(log.get("positive traces", []))
    collided = set(log.get("positive collided traces", crashed or [])) & pos
    skipped = (set(log.get("positive deviated traces", [])) & pos) - collided
    if not pos and log.get("num_positive_traces"):  # HSCC logs only have the count
        return {"requested": requested, "clean": log["num_positive_traces"], "skipped": 0, "collided": 0,
                "checked": False}
    return {"requested": requested, "clean": len(pos) - len(collided) - len(skipped), "skipped": len(skipped),
            "collided": len(collided), "checked": True}


HSCC_COLLISIONS = os.path.join(ROOT, "paper_journal", "benchmark", "hscc_collisions.json")


def hscc(exp, requested):
    """HSCC's runs, with the current collision check run on them afterwards (hscc_collisions.py)."""
    crashed = json.load(open(HSCC_COLLISIONS)).get(exp, {}) if os.path.exists(HSCC_COLLISIONS) else {}
    return counts(os.path.join(HSCC, exp, "out", "cr_simulations", "summary_log.json"), requested, set(crashed))


def sim(base, exp, simulator, requested, complete=None):
    """complete: the number of plans, below that many runs the simulator is still running and there is no bar."""
    bar = counts(os.path.join(base, exp, f"sim_{simulator}", "summary_log.json"), requested)
    if bar and complete is not None:
        log = json.load(open(os.path.join(base, exp, f"sim_{simulator}", "summary_log.json")))
        if log["total_runs"] < min(requested, complete):
            return None  # still running
    return bar


def with_planned(bar, planned):
    """Mark the runs that never got a plan. bar counts are of the requested runs."""
    if bar is not None:
        bar["unplanned"] = bar["requested"] - planned
    return bar


def planned_restarts(exp, hscc_run=False):
    folder = os.path.join(HSCC, exp, "out") if hscc_run else os.path.join(refined_base(exp), exp)
    planned, _, _ = R.planning_status(os.path.join(folder, "summary.json"))
    return planned


# the paper's feedback plan set: out/exp_00k_<FEEDBACK>, conf40k (path_modes/rise_conf40k.sh, 40000 conflicts
# per plan). rise is the earlier set with 10000 conflicts (rise_capped.sh)
FEEDBACK = "conf40k"


def planned_rise(rise):
    return R.load(os.path.join(BENCH, rise, "times.json"), {}).get("plans", 0)


def collect():
    data = {"old": {}, "new": {}, "variability": {}}
    for exp in OLD:
        data["old"][exp] = {"HSCC": hscc(exp, 10), "Frenetix": sim(BENCH, exp, "default", 10),
                            "BeamNG": sim(BENCH, exp, "beamng", 10)}
    for exp, base in NEW:
        data["new"][exp] = {"Frenetix": sim(base, exp, "default", 10), "BeamNG": sim(base, exp, "beamng", 10)}
    for exp in VARIABILITY:
        rise = f"{exp[:7]}_{FEEDBACK}"
        p, pr = planned_restarts(exp), planned_rise(rise)
        bars = {"HSCC": with_planned(hscc(exp, 50), planned_restarts(exp, hscc_run=True)),
                "Frenetix": with_planned(sim(refined_base(exp), exp, "default", 50), p),
                "BeamNG": with_planned(sim(refined_base(exp), exp, "beamng", 50), p),
                "rise0.7, Frenetix": with_planned(sim(BENCH, rise, "default", 50), pr)}
        rb = sim(BENCH, rise, "beamng", 50, complete=pr)
        if rb:
            bars["rise0.7, BeamNG"] = with_planned(rb, pr)
        data["variability"][exp] = bars
    data["planning"] = {exp: {"HSCC": R.paper_planning_seconds(exp),
                              "now": R.load(os.path.join(refined_base(exp) if exp.endswith("_b") else BENCH, exp,
                                                         "times.json"), {}).get("plan")}
                        for exp in OLD + VARIABILITY}
    return data


if __name__ == "__main__":
    data = collect()
    os.makedirs(OUT, exist_ok=True)
    json.dump(data, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    for group, exps in data.items():
        if group == "planning":
            continue
        for exp, bars in exps.items():
            print(group, exp, {m: (b["clean"], b["skipped"], b["collided"], b.get("unplanned", 0)) if b else None for m, b in bars.items()})
