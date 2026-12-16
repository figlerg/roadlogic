"""Merge feedback plan sets planned along different automaton paths (diverse.py with DIVERSE_PATH=0, 1, ...)
into one set, for a one_of whose alternatives are all possible. diverse.py plans along a single path, so
each path gets its share of the plans and this script joins them.

    python paper_journal/path_modes/merge_paths.py <out folder> <path folder>...

Each <path folder> is a DIVERSE_SAVE folder with its diverse.py output next to it as <path folder>.json.
Writes <out folder>/0001.pkl, ... (the paths in the given order) and <out folder>.json in diverse.py's format:
seconds and plans summed, the similarity computed over the merged set as diverse.py does.
"""
import contextlib
import glob
import io
import json
import os
import pickle
import shutil
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from commonroad_extensions.plan_execution.map_plan import compute_similarity_matrix  # noqa: E402


def main(out, parts):
    os.makedirs(out, exist_ok=True)
    plans, results = [], []
    for part in parts:
        results.append(json.load(open(part + ".json")))
        for f in sorted(glob.glob(os.path.join(part, "*.pkl"))):
            plans.append(pickle.load(open(f, "rb")))
            shutil.copy(f, os.path.join(out, f"{len(plans):04d}.pkl"))
    with contextlib.redirect_stdout(io.StringIO()):
        matrix = np.array(compute_similarity_matrix(plans, up_to_time=float("inf")))
    off = matrix[~np.eye(len(plans), dtype=bool)]
    merged = dict(results[0])
    seconds = round(sum(r["seconds"] for r in results), 1)
    merged.update(n=sum(r["n"] for r in results), plans=len(plans), seconds=seconds,
                  seconds_per_plan=round(seconds / max(len(plans), 1), 2),
                  mean_similarity=round(float(off.mean()), 3), max_similarity=round(float(off.max()), 3),
                  lengths=sorted({p.max_t for p in plans}), per_plan=sum((r["per_plan"] for r in results), []),
                  curve={}, paths=[{"folder": os.path.basename(p), "plans": r["plans"], "seconds": r["seconds"],
                                    "mean_similarity": r["mean_similarity"]} for p, r in zip(parts, results)])
    with open(out.rstrip("/") + ".json", "w") as f:
        f.write(json.dumps(merged) + "\n")
    print(json.dumps({k: merged[k] for k in ("plans", "seconds", "mean_similarity")}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
