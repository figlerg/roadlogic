#!/usr/bin/env bash
# The refined strategy on the seven new examples again, after final_2026-12-17.sh, on an idle machine. The first run
# dropped the samples' initial distance for these specs, so the remaining parameters (lane-change acceleration and
# braking) changed nothing without a lane change and up to 50 samples gave one and the same plan. Now the sampled
# distance is the gap between the two vehicles (run_benchmark.py), Frenetix only as before, then the figures.
#
#     bash paper_journal/path_modes/refined_new_2026-12-17.sh
#
# Log: overnight_2026-12-16.log in the repository root, done when it says "all done (refined new)".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
R=paper_journal/benchmark/out_refined_pure
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

say "(refined new) waiting for final_2026-12-17.sh"
while ps -eo args | grep -q "[f]inal_2026-12-17.sh"; do sleep 60; done
say "(refined new) start"
ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=$R python paper_journal/benchmark/run_benchmark.py --workers 1 \
    --sim-jobs 6 --only keep_duration_phase_b keep_relational_distance_b speed_relative_b duration_nested_b \
    one_of_nested_b one_of_first_impossible_b >> "$LOG" 2>&1 || say "(refined new) FAILED"
ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=$R ROADLOGIC_BENCH_SPECS=paper_journal/tuning/C/specs \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 6 --only keep_phase_scope_b \
    >> "$LOG" 2>&1 || say "(refined new, round C) FAILED"
bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"
say "all done (refined new)"
