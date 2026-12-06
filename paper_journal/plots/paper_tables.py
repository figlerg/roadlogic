"""The journal paper's result tables, from saved results only (never runs anything):
paper_journal/benchmark/out/ (run_benchmark.py) and paper_journal/beamng/beamng_<date>_{plain,variability}.jsonl
(run_beamng.py). Writes paper_journal/plots/tables/paper_tables.md (to read) and paper_tables.tex (booktabs).

    python paper_journal/plots/paper_tables.py [--plain 2026-12-05_plain] [--variability 2026-12-06_variability_all]

Frenetix columns use the defaults (sim_default). "d" counts positive runs that skipped a waypoint of the plan.
Collisions count runs of any verdict in which two car outlines overlap (monitoring/collisions.py).
BeamNG runs the same plans, all of them (Frenetix on the same plans in brackets for the variability experiments).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "paper_journal", "benchmark")]
import report as R  # noqa: E402
from run_benchmark import INCONSISTENT, NEW, PAPER_VANILLA, PAPER_VARIABILITY  # noqa: E402

NAMES = {"exp_001": "Follow", "exp_002": "Overtake", "exp_003": "Overtake + 3rd actor", "exp_004": "Overtake + fixed lane",
         "exp_005": "Overtake + obstacle", "exp_006": "Change lane", "exp_007": "Dodge obstacle"}


def beamng(name):
    path = os.path.join(ROOT, "paper_journal", "beamng", f"beamng_{name}.jsonl")
    rows = {}
    for line in open(path):
        r = json.loads(line)
        pos = lambda d: sum(v == "POSITIVE" for v in d.values())
        rows[r["experiment"]] = {"beamng": pos(r["beamng"]), "frenetix": pos(r["commonroad"]), "n": len(r["simulated"]),
                                 "collisions": sum(1 for v in r["collisions"].values() if v)}
    return rows


def frenetix(exp):
    v = R.verdicts(os.path.join(R.OUT, exp, "sim_default", "summary_log.json"))
    if not v:
        return "-"
    pos, ok, total, dev = v
    return f"{pos}/{ok}" + (f" ({dev} d)" if dev else "")


def frenetix_collisions(exp):
    """Frenetix runs (any verdict) in which two cars overlap, from the summary's collision check."""
    log = R.load(os.path.join(R.OUT, exp, "sim_default", "summary_log.json"))
    return str(len(log["collisions"])) if log and "collisions" in log else "-"


def hscc(exp):
    log = R.load(os.path.join(ROOT, "experiments_src", exp, "out", "cr_simulations", "summary_log.json"), {})
    return f"{log['num_positive_traces']}/{log['successful_runs']}" if log else "-"


def seconds(exp):
    t = R.load(os.path.join(R.OUT, exp, "times.json"), {})
    return f"{t['plan']:.0f}" if "plan" in t else "-"


def benchmark_rows(bn_plain, bn_var):
    rows = []
    for exp in PAPER_VANILLA + PAPER_VARIABILITY:
        base = exp[:7]
        var = exp.endswith("_b")
        b = (bn_var if var else bn_plain).get(exp)
        bcell = f"{b['beamng']}/{b['n']}" + (f" [{b['frenetix']}/{b['n']}]" if var else "") if b else "-"
        planned, noplan, timeout = R.planning_status(os.path.join(R.OUT, exp, "summary.json"), None if var else 10)
        rows.append([f"{exp[4:7]}{'-r' if var else '-b'}", NAMES[base] + (" (var.)" if var else ""),
                     f"{planned}/{noplan}/{timeout}", R.paper_planning_seconds(exp) or "-", seconds(exp),
                     hscc(exp), frenetix(exp), frenetix_collisions(exp), bcell, str(b["collisions"]) if b else "-"])
    head = ["exp", "scenario", "planned/no plan/timeout", "plan s HSCC", "plan s now", "positive HSCC",
            "positive Frenetix", "Frenetix collisions", "positive BeamNG", "BeamNG collisions"]
    return head, rows


def new_rows(bn_plain):
    rows = []
    for name, what in NEW.items():
        b = bn_plain.get(name)
        rows.append([name, what, seconds(name), frenetix(name), frenetix_collisions(name), f"{b['beamng']}/{b['n']}" if b else "-",
                     str(b["collisions"]) if b else "-"])
    return ["example", "what it shows", "plan s", "positive Frenetix", "Frenetix collisions", "positive BeamNG",
            "BeamNG collisions"], rows


def inconsistent_rows():
    rows = []
    for name, what in INCONSISTENT.items():
        t = R.load(os.path.join(R.OUT, name, "times.json"), {})
        rows.append([name, what, t.get("outcome", "-"), f"{t['plan']:.1f}" if "plan" in t else "-"])
    return ["example", "the contradiction", "result", "seconds"], rows


def markdown(title, head, rows):
    out = [f"## {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def latex(title, head, rows):
    esc = lambda s: str(s).replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")
    out = [f"% {title}", r"\begin{tabular}{" + "l" * 2 + "r" * (len(head) - 2) + "}", r"\toprule",
           " & ".join(esc(h) for h in head) + r" \\", r"\midrule"]
    out += [" & ".join(esc(c) for c in r) + r" \\" for r in rows]
    out += [r"\bottomrule", r"\end{tabular}", ""]
    return "\n".join(out)


def main(plain, variability):
    bn_plain, bn_var = beamng(plain), beamng(variability)
    tables = [("HSCC benchmark, rerun", *benchmark_rows(bn_plain, bn_var)),
              ("New examples, 10 plans each", *new_rows(bn_plain)),
              ("Inconsistent specifications, planning only", *inconsistent_rows())]
    folder = os.path.join(HERE, "tables")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "paper_tables.md"), "w") as f:
        f.write(f"# Result tables (benchmark out/, BeamNG {plain} and {variability})\n\n" + __doc__.split("\n\n")[2] + "\n\n")
        f.write("\n".join(markdown(*t) for t in tables))
    with open(os.path.join(folder, "paper_tables.tex"), "w") as f:
        f.write("\n".join(latex(*t) for t in tables))
    print("wrote", folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--plain", default="2026-12-05_plain")
    p.add_argument("--variability", default="2026-12-06_variability_all")
    a = p.parse_args()
    main(a.plain, a.variability)
