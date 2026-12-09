"""Per-run outcome counts for the paper's result figures, from saved summary logs only.

    python paper_journal/plots/results_data.py

Writes paper_journal/plots/result_bars/results.json, read by results_figs.py. Each bar counts the
requested runs as clean positive, positive with a skipped waypoint, positive with a collision, and
rejected by the monitor, and not planned (no plan exists, or planning timed out). A positive run with both a collision and a skipped
waypoint counts as a collision. Skipped waypoints are only detected for Frenetix. The HSCC runs were
not checked for either.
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
NEW = [("keep_scenario_scope", BENCH), ("keep_phase_scope", TUNED), ("keep_lane_modifier", TUNED),
       ("keep_relational_distance", BENCH), ("speed_relative", BENCH), ("duration_nested", BENCH),
       ("one_of_first_impossible", BENCH)]
VARIABILITY = [f"{e}_b" for e in OLD]


def counts(log_path, requested):
    """One bar from a summary_log.json, or None if there is none."""
    if not os.path.exists(log_path):
        return None
    log = json.load(open(log_path))
    pos = set(log.get("positive traces", []))
    collided = set(log.get("positive collided traces", [])) & pos
    skipped = (set(log.get("positive deviated traces", [])) & pos) - collided
    if not pos and log.get("num_positive_traces"):  # HSCC logs only have the count
        return {"requested": requested, "clean": log["num_positive_traces"], "skipped": 0, "collided": 0,
                "checked": False}
    return {"requested": requested, "clean": len(pos) - len(collided) - len(skipped), "skipped": len(skipped),
            "collided": len(collided), "checked": True}


def hscc(exp, requested):
    return counts(os.path.join(HSCC, exp, "out", "cr_simulations", "summary_log.json"), requested)


def sim(base, exp, simulator, requested, complete=False):
    bar = counts(os.path.join(base, exp, f"sim_{simulator}", "summary_log.json"), requested)
    if bar and complete:
        log = json.load(open(os.path.join(base, exp, f"sim_{simulator}", "summary_log.json")))
        if log["total_runs"] < requested:
            return None  # still running
    return bar


def with_planned(bar, planned):
    """Mark the runs that never got a plan. bar counts are of the requested runs."""
    if bar is not None:
        bar["unplanned"] = bar["requested"] - planned
    return bar


def planned_restarts(exp, hscc_run=False):
    folder = os.path.join(HSCC, exp, "out") if hscc_run else os.path.join(BENCH, exp)
    planned, _, _ = R.planning_status(os.path.join(folder, "summary.json"))
    return planned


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
        rise = f"{exp[:7]}_rise"
        p, pr = planned_restarts(exp), planned_rise(rise)
        bars = {"HSCC": with_planned(hscc(exp, 50), planned_restarts(exp, hscc_run=True)),
                "Frenetix": with_planned(sim(BENCH, exp, "default", 50), p),
                "BeamNG": with_planned(sim(BENCH, exp, "beamng", 50), p),
                "rise0.7, Frenetix": with_planned(sim(BENCH, rise, "default", 50), pr)}
        rb = sim(BENCH, rise, "beamng", 50, complete=True)
        if rb:
            bars["rise0.7, BeamNG"] = with_planned(rb, pr)
        data["variability"][exp] = bars
    data["planning"] = {exp: {"HSCC": R.paper_planning_seconds(exp),
                              "now": R.load(os.path.join(BENCH, exp, "times.json"), {}).get("plan")}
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
