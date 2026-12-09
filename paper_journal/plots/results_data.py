"""Per-run outcome counts for the paper's result figures, from saved summary logs only.

    python paper_journal/plots/results_data.py

Writes paper_journal/plots/result_bars/results.json, read by results_figs.py. Each bar counts the
requested runs as clean positive, positive with a skipped waypoint, positive with a collision, and
not positive (rejected, no plan or timeout). A positive run with both a collision and a skipped
waypoint counts as a collision. Skipped waypoints are only detected for Frenetix. The HSCC runs were
not checked for either.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BENCH = os.path.join(ROOT, "paper_journal", "benchmark", "out")
TUNED = os.path.join(ROOT, "paper_journal", "tuning", "C", "out")
HSCC = os.path.join(ROOT, "experiments_src")
OUT = os.path.join(HERE, "result_bars")

OLD = ["exp_001", "exp_002", "exp_003", "exp_004", "exp_005", "exp_006", "exp_007"]
# the selection of SELECTED_EXAMPLES.md, with the round C specs where they are used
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


def collect():
    data = {"old": {}, "new": {}, "variability": {}}
    for exp in OLD:
        data["old"][exp] = {"HSCC": hscc(exp, 10), "Frenetix": sim(BENCH, exp, "default", 10),
                            "BeamNG": sim(BENCH, exp, "beamng", 10)}
    for exp, base in NEW:
        data["new"][exp] = {"Frenetix": sim(base, exp, "default", 10), "BeamNG": sim(base, exp, "beamng", 10)}
    for exp in VARIABILITY:
        rise = f"{exp[:7]}_rise"
        bars = {"HSCC": hscc(exp, 50), "Frenetix": sim(BENCH, exp, "default", 50),
                "BeamNG": sim(BENCH, exp, "beamng", 50), "rise0.7, Frenetix": sim(BENCH, rise, "default", 50)}
        rb = sim(BENCH, rise, "beamng", 50, complete=True)
        if rb:
            bars["rise0.7, BeamNG"] = rb
        data["variability"][exp] = bars
    return data


if __name__ == "__main__":
    data = collect()
    os.makedirs(OUT, exist_ok=True)
    json.dump(data, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    for group, exps in data.items():
        for exp, bars in exps.items():
            print(group, exp, {m: (b["clean"], b["skipped"], b["collided"]) if b else None for m, b in bars.items()})
