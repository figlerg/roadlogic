#!/usr/bin/env bash
# Resumes overnight_2026-12-16b.sh after it was paused for refined exp_007_b, whose samples placed the obstacle
# against the pure spec (run_benchmark.py PLACED_BY_SPEC):
# 1. refined exp_007_b planned and simulated alone, so its planning time is clean
# 2. BeamNG on the rest of the refined plans (Fig. 10), figures redrawn every hour meanwhile
# 3. BeamNG on the feedback plans of the new examples (no paper figure)
#
#     bash paper_journal/path_modes/resume_2026-12-17.sh
#
# Log: overnight_2026-12-16.log in the repository root, done when it says "all done (resume)".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }
regenerate() { bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"; }

say "(resume) refined exp_007_b alone"
ROADLOGIC_REFINED_PURE=1 ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_refined_pure \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 6 --only exp_007_b >> "$LOG" 2>&1 \
    || say "refined exp_007_b FAILED"
regenerate

( while sleep 3600; do regenerate; done ) &
hourly=$!
bash paper_journal/beamng/rerun_damage.sh refined_pure
kill $hourly
regenerate
bash paper_journal/beamng/rerun_damage.sh swap_feedback
regenerate
say "all done (resume)"
