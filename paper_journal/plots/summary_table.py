"""The diversity summary table for all 14 scenarios: per strategy the mean pairwise similarity, the number of
plans and the time it took to generate them. Reads only saved data, never runs anything.

    python paper_journal/plots/summary_table.py

Writes tables/summary_diversity.tex (booktabs, no table environment) and tables/summary_diversity.csv (the
same numbers unformatted, seconds for the time).

Strategies and sources:
  base       the 10 plans of the vanilla experiment, every 60th model of one solver (HSCC's base strategy).
             Time: planning of out_idle/<scenario>/times.json (rerun alone on the machine), else out/
  refined    one restarted solver per sampled parameter instance (HSCC's refined strategy, rerun on the current
             code with HSCC's sampled instances). Time: planning of out_idle/exp_00k_b (rerun alone, planning only) when
             it planned as many instances, else out/exp_00k_b/times.json. Not run on the
             new scenarios
  diversity  feedback (\\diverse), one open solver, 40000 conflicts per plan (path_modes/out_journal_conf40k).
             Time: the solver run of rise_<scenario>.json (the new scenarios measured alone on the machine), or of
             the idle rerun in out_journal_conf40k_idle when that found the same plans
Sim is the mean off-diagonal IoU of similarity_data.py's matrix, n the plans in it. The time is planning only,
from the spec to the last plan, without simulation and monitoring. No mean row: the scenarios leave very
different freedom, so the strategies are compared per scenario.
"""
import csv
import json
import os

import numpy as np
from plot_config import DIVERSE  # noqa: E402  the paper's name for the diversity strategy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BENCH = os.path.join(ROOT, "paper_journal", "benchmark", "out")
TUNED = os.path.join(ROOT, "paper_journal", "tuning", "C", "out")
FEEDBACK = os.path.join(ROOT, "paper_journal", "path_modes", "out_journal_conf40k")
IDLE = os.path.join(ROOT, "paper_journal", "benchmark", "out_idle")
FEEDBACK_IDLE = os.path.join(ROOT, "paper_journal", "path_modes", "out_journal_conf40k_idle")
SIMILARITY = os.path.join(HERE, "similarity")
OUT = os.path.join(HERE, "tables")
OLD = [("exp_001", "Follow"), ("exp_002", "Overtake"), ("exp_003", "Overtake + 3rd actor"),
       ("exp_004", "Overtake + fixed lane"), ("exp_005", "Overtake + obstacle"), ("exp_006", "Change lane"),
       ("exp_007", "Dodge obstacle")]
from plot_config import NEW_EXAMPLES, REFINED_PURE, TUNED_EXAMPLES  # noqa: E402
NEW = NEW_EXAMPLES
FOLDER = {name: TUNED for name in TUNED_EXAMPLES}
REFINED = os.path.join(ROOT, "paper_journal", "benchmark", REFINED_PURE)
STRATEGIES = ["base", "refined", "diversity"]


def similarity(strategy, exp):
    """(mean pairwise similarity, plans) from a saved matrix, None without one."""
    path = os.path.join(SIMILARITY, f"{strategy}_{exp}.txt")
    if not os.path.exists(path):
        return None
    m = np.atleast_2d(np.loadtxt(path))
    return float(m[~np.eye(len(m), dtype=bool)].mean()), len(m)


def plan_seconds(path, key):
    return json.load(open(path))[key] if os.path.exists(path) else None


def idle_feedback_seconds(exp):
    """The time of the idle rerun of the feedback planning (path_modes/idle_2026-12-15.sh), when it found the
    same plans as the run the table's other numbers come from (plan count and similarity equal), else None."""
    idle, first = os.path.join(FEEDBACK_IDLE, f"rise_{exp}.json"), os.path.join(FEEDBACK, f"rise_{exp}.json")
    if not (os.path.exists(idle) and os.path.exists(first)):
        return None
    a, b = json.load(open(idle)), json.load(open(first))
    same = a["plans"] == b["plans"] and a["mean_similarity"] == b["mean_similarity"]
    return a["seconds"] if same else None


def idle_refined_seconds(exp):
    """The planning time of the idle rerun of the refined strategy (out_idle/exp_00k_b, planning only), when it
    planned as many instances as the run the table's other numbers come from, else None. Each instance has a
    time limit, so on another machine load a different number of instances may get a plan."""
    idle, first = os.path.join(IDLE, exp + "_b"), os.path.join(BENCH, exp + "_b")
    count = lambda folder: len([f for f in os.listdir(os.path.join(folder, "serialized_models")) if f.endswith(".pkl")]) \
        if os.path.isdir(os.path.join(folder, "serialized_models")) else None
    t = plan_seconds(os.path.join(idle, "times.json"), "plan")
    return t if t is not None and count(idle) is not None and count(idle) == count(first) else None


def cell(strategy, exp):
    """{"sim", "n", "t"} or None where the strategy was not run."""
    matrix = {"base": "base", "refined": "restarts", "diversity": "rise"}[strategy]
    s = similarity(matrix, exp)
    if s is None:
        return None
    if strategy == "base":
        idle = os.path.join(IDLE, exp, "times.json")      # measured on an idle machine, when there is such a run
        t = plan_seconds(idle if os.path.exists(idle) else os.path.join(FOLDER.get(exp, BENCH), exp, "times.json"), "plan")
    elif strategy == "refined":
        pure = os.path.join(REFINED, exp + "_b", "times.json")    # planned alone on an idle machine
        t = plan_seconds(pure, "plan") if os.path.exists(pure) else \
            idle_refined_seconds(exp) or plan_seconds(os.path.join(BENCH, exp + "_b", "times.json"), "plan")
    else:
        t = plan_seconds(os.path.join(FEEDBACK, f"rise_{exp}.json"), "seconds")
        t = idle_feedback_seconds(exp) or t
    return {"sim": s[0], "n": s[1], "t": t, "tpp": t / s[1] if t is not None and s[1] else None}


def duration(seconds):
    s = int(round(seconds))
    h, rest = divmod(s, 3600)
    m, s = divmod(rest, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m{s:02d}s"


def tex_cells(c):
    if c is None:
        return ["--", "--", "--"]
    return [f"{c['sim']:.2f}", str(c["n"]), per_plan(c["t"], c["n"])]


def per_plan(seconds, n):
    """Planning time per plan in seconds, one decimal below 100 s."""
    if seconds is None or not n:
        return "--"
    v = seconds / n
    return f"{v:.1f}" if v < 100 else f"{v:.0f}"


def tex_escape(text):
    return text.replace("_", r"\_").replace("&", r"\&")


def main():
    rows = [(exp[4:] if exp.startswith("exp_") else f"{i:03d}", name, {s: cell(s, exp) for s in STRATEGIES})
            for i, (exp, name) in enumerate(OLD + NEW, 1)]
    os.makedirs(OUT, exist_ok=True)

    lines = [r"% generated by paper_journal/plots/summary_table.py, do not edit",
             r"% Sim: mean pairwise IoU similarity (lower is more diverse), n: plans, t: planning time per plan in seconds.",
             r"\begin{tabular}{rl" + "rrr" * len(STRATEGIES) + "}", r"\toprule",
             r" & & \multicolumn{3}{c}{base} & \multicolumn{3}{c}{refined} & \multicolumn{3}{c}{" + DIVERSE + r"} \\",
             r"\cmidrule(lr){3-5} \cmidrule(lr){6-8} \cmidrule(lr){9-11}",
             r"ID & Scenario & Sim & $n$ & $t$\,(s) & Sim & $n$ & $t$\,(s) & Sim & $n$ & $t$\,(s) \\", r"\midrule"]
    for k, (ident, name, cells) in enumerate(rows):
        if k == len(OLD):
            lines.append(r"\midrule")
        lines.append(" & ".join([ident, tex_escape(name)] + sum((tex_cells(cells[s]) for s in STRATEGIES), [])) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    with open(os.path.join(OUT, "summary_diversity.tex"), "w") as f:
        f.write("\n".join(lines) + "\n")

    with open(os.path.join(OUT, "summary_diversity.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "scenario"] + [f"{s}_{k}" for s in STRATEGIES for k in ("sim", "n", "t_seconds", "t_per_plan")])
        for ident, name, cells in rows:
            w.writerow([ident, name] + [("" if c is None or c[k] is None else round(c[k], 3) if k != "n" else c[k])
                                        for s in STRATEGIES for c in [cells[s]] for k in ("sim", "n", "t", "tpp")])
    print("wrote", os.path.join(OUT, "summary_diversity.tex"), os.path.join(OUT, "summary_diversity.csv"))


if __name__ == "__main__":
    main()
