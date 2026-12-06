"""A BeamNG result file with its verdicts read again from the current summaries, after remonitor.py.

    python paper_journal/beamng/refresh_verdicts.py <old name> <new name>

Reads paper_journal/beamng/beamng_<old>.jsonl and writes beamng_<new>.jsonl, the same rows with "beamng"
from benchmark/out/<exp>/sim_beamng/summary_log.json and "commonroad" from sim_default. Prints each
experiment whose positive count changed. Simulations are not run again.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "benchmark", "out")
sys.path.insert(0, HERE)
from run_beamng import verdicts  # noqa: E402


def refresh(row):
    for key, sim in (("beamng", "sim_beamng"), ("commonroad", "sim_default")):
        summary = json.load(open(os.path.join(OUT, row["experiment"], sim, "summary_log.json")))
        new = verdicts(summary, list(row[key]))
        before, after = (sum(v == "POSITIVE" for v in d.values()) for d in (row[key], new))
        if before != after:
            print(f"{row['experiment']} {key}: {before} -> {after} positive of {len(new)}")
        row[key] = new
    return row


def main(old, new):
    rows = [refresh(json.loads(l)) for l in open(os.path.join(HERE, f"beamng_{old}.jsonl"))]
    with open(os.path.join(HERE, f"beamng_{new}.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:3])
