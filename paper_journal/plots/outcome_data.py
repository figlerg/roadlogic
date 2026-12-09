"""What became of every requested run, per experiment and method, from saved results only.

    python paper_journal/plots/outcome_data.py [--plain 2026-12-07_plain] [--variability 2026-12-07_variability_all]

Writes paper_journal/plots/outcomes/outcomes.json, read by outcome_bars.py. Per experiment and
method: requested runs, positive, positive with a collision, rejected by the monitor (or no
monitoring result), no plan, planning timeout. They add up to the requested runs.

Methods: HSCC (the paper's stored runs), Frenetix and BeamNG on the current benchmark plans, and
for the variability experiments Frenetix on the rise0.7 plans (run_rise.py). BeamNG on the rise
plans is added when beamng_<date>_rise.jsonl exists. The HSCC runs were not checked for collisions.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "paper_journal", "benchmark")]
import report as R  # noqa: E402
from run_benchmark import PAPER_VANILLA, PAPER_VARIABILITY  # noqa: E402

BEAMNG = os.path.join(ROOT, "paper_journal", "beamng")
OUT = os.path.join(HERE, "outcomes")
VARIABILITY_RUNS = 50
VANILLA_RUNS = 10


def outcome(requested, planned, noplan, timeout, positive, collided):
    """One bar. Planned runs that are not positive count as rejected."""
    return {"requested": requested, "positive": positive - collided, "positive_collision": collided,
            "rejected": planned - positive, "no_plan": noplan, "timeout": timeout}


def from_summary_log(path, requested, noplan=0, timeout=0, planned=None):
    log = R.load(path)
    if not log:
        return None
    planned = log["total_runs"] if planned is None else planned
    return outcome(requested, planned, noplan, timeout, log["num_positive_traces"], log.get("num_positive_collided", 0))


def hscc(exp, requested):
    out = os.path.join(ROOT, "experiments_src", exp, "out")
    if exp.endswith("_b"):
        planned, noplan, timeout = R.planning_status(os.path.join(out, "summary.json"))
    else:
        planned, noplan, timeout = requested, 0, 0
    log = R.load(os.path.join(out, "cr_simulations", "summary_log.json"))
    return outcome(requested, planned, noplan, timeout, log["num_positive_traces"], 0)


def frenetix(exp, requested):
    planned, noplan, timeout = R.planning_status(os.path.join(R.OUT, exp, "summary.json"),
                                                 None if exp.endswith("_b") else requested)
    return from_summary_log(os.path.join(R.OUT, exp, "sim_default", "summary_log.json"), requested,
                            noplan, timeout, planned)


def rise_frenetix(exp, requested):
    t = R.load(os.path.join(R.OUT, f"{exp}_rise", "times.json"), {})
    planned = t.get("plans", 0)
    return from_summary_log(os.path.join(R.OUT, f"{exp}_rise", "sim_default", "summary_log.json"), requested,
                            requested - planned, 0, planned)


def beamng_rows(name):
    path = os.path.join(BEAMNG, f"beamng_{name}.jsonl")
    if not os.path.exists(path):
        return {}
    return {r["experiment"]: r for r in map(json.loads, open(path))}


def beamng(row, requested, noplan, timeout):
    if row is None:
        return None
    v = row["beamng"]
    positive = sum(x == "POSITIVE" for x in v.values())
    collided = sum(1 for s, x in v.items() if x == "POSITIVE" and row["collisions"].get(s))
    return outcome(requested, len(v), noplan, timeout, positive, collided)


def collect(plain, variability, rise):
    bn_plain, bn_var, bn_rise = beamng_rows(plain), beamng_rows(variability), beamng_rows(rise)
    data = {"vanilla": {}, "variability": {}}
    for exp in PAPER_VANILLA:
        data["vanilla"][exp] = {"HSCC": hscc(exp, VANILLA_RUNS), "Frenetix": frenetix(exp, VANILLA_RUNS),
                                "BeamNG": beamng(bn_plain.get(exp), VANILLA_RUNS, 0, 0)}
    for exp in PAPER_VARIABILITY:
        f = frenetix(exp, VARIABILITY_RUNS)
        r = rise_frenetix(exp[:7], VARIABILITY_RUNS)
        bars = {"HSCC": hscc(exp, VARIABILITY_RUNS), "restarts, Frenetix": f,
                "restarts, BeamNG": beamng(bn_var.get(exp), VARIABILITY_RUNS, f["no_plan"], f["timeout"]),
                "rise0.7, Frenetix": r}
        if bn_rise:
            bars["rise0.7, BeamNG"] = beamng(bn_rise.get(f"{exp[:7]}_rise"), VARIABILITY_RUNS,
                                             r["no_plan"], r["timeout"])
        data["variability"][exp] = bars
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plain", default="2026-12-07_plain")
    ap.add_argument("--variability", default="2026-12-07_variability_all")
    ap.add_argument("--rise", default="none", help="BeamNG rise file name, e.g. 2026-12-09_rise")
    a = ap.parse_args()
    data = collect(a.plain, a.variability, a.rise)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "outcomes.json"), "w") as f:
        json.dump(data, f, indent=1)
    for group, exps in data.items():
        for exp, bars in exps.items():
            print(group, exp, {m: (b["positive"] + b["positive_collision"], b["requested"]) if b else None
                               for m, b in bars.items()})


if __name__ == "__main__":
    main()
