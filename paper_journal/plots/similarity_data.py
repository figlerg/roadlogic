"""The data of the similarity figure (Fig. 7): one IoU matrix per experiment and strategy, from saved plans.

    python paper_journal/plots/similarity_data.py

Strategies, all on the current code and the benchmark's specs:
  base      the 10 plans of the vanilla experiment (paper_journal/benchmark/out/exp_00k/serialized_models),
            HSCC's base strategy, every 60th model of one solver
  restarts  the plans of the variability experiment (out/exp_00k_b/serialized_models), HSCC's refined
            strategy, one restarted solver per sampled instance, in file name order as in HSCC
  rise      rise0.7 with 40000 conflicts, bound capped at 0.9, no horizon limit
            (paper_journal/path_modes/out_journal_conf40k/rise_exp_00k, from rise_conf40k.sh), one open solver,
            in the order found

The similarity of two plans is the IoU of their footprints (map_plan.compute_similarity_matrix), as in
HSCC. The base and rise strategies also on the seven new examples (base_<name>.txt, rise_<name>.txt), rise
once path_modes/overnight_2026-12-14.sh has planned them.
Writes paper_journal/plots/similarity/<strategy>_exp_00k.txt. similarity_fig.py draws them.
"""
import os
import pickle
import sys
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT]
BENCH = os.path.join(ROOT, "paper_journal", "benchmark", "out")
RISE = os.path.join(ROOT, "paper_journal", "path_modes", "out_journal_conf40k")
OUT = os.path.join(HERE, "similarity")
EXPS = [f"exp_00{i}" for i in range(1, 8)]
TUNED = os.path.join(ROOT, "paper_journal", "tuning", "C", "out")
sys.path.insert(0, HERE)
from plot_config import NEW_EXAMPLES, REFINED_PURE, TUNED_EXAMPLES  # noqa: E402
REFINED = os.path.join(ROOT, "paper_journal", "benchmark", REFINED_PURE)
# the new examples, the round C one from the tuned specs
NEW = {name: TUNED if name in TUNED_EXAMPLES else BENCH for name, _ in NEW_EXAMPLES}


def refined(e):
    """The refined plans: the run on the pure specs once it is there, else the earlier run on HSCC's specs."""
    pure = os.path.join(REFINED, e + "_b", "serialized_models")
    return pure if os.path.isdir(pure) else os.path.join(BENCH, e + "_b", "serialized_models")


SOURCES = {"base": lambda e: os.path.join(NEW.get(e, BENCH), e, "serialized_models"),
           "restarts": refined,
           "rise": lambda e: os.path.join(RISE, "rise_" + e)}


def load_plans(folder):
    names = sorted(f for f in os.listdir(folder) if f.endswith(".pkl")) if os.path.isdir(folder) else []
    plans = []
    for name in names:
        with open(os.path.join(folder, name), "rb") as f:
            plans.append(pickle.load(f))
    return plans


def main():
    warnings.filterwarnings("ignore")
    from commonroad_extensions.plan_execution.map_plan import compute_similarity_matrix
    os.makedirs(OUT, exist_ok=True)
    for strategy, folder in SOURCES.items():
        for exp in EXPS + list(NEW):
            plans = load_plans(folder(exp))
            if len(plans) < 2:
                print(f"skip {strategy} {exp}: {len(plans)} plans")
                continue
            m = np.array(compute_similarity_matrix(plans, up_to_time=float("inf")))
            np.savetxt(os.path.join(OUT, f"{strategy}_{exp}.txt"), m, fmt="%.3f")
            off = m[~np.eye(len(m), dtype=bool)]
            print(f"{strategy} {exp}: {len(plans)} plans, mean similarity {off.mean():.2f}")


if __name__ == "__main__":
    main()
