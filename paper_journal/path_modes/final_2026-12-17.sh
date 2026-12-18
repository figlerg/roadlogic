#!/usr/bin/env bash
# The rest of 2026-12-17 after resume_2026-12-17.sh was stopped (its refined_pure restart had moved the finished
# BeamNG runs aside, rerun_damage.sh now keeps them in place):
# 1. BeamNG on the missing refined runs (exp_005_b's last one, exp_006_b, exp_007_b), figures redrawn hourly
# 2. quiet window: BeamNG's instrumentation and monitoring timed for the two swapped-in examples (time_judge.py),
#    nothing else on the machine
# 3. figures redrawn, then BeamNG on the feedback plans of the new examples (no paper figure)
#
#     bash paper_journal/path_modes/final_2026-12-17.sh
#
# Log: overnight_2026-12-16.log in the repository root, the quiet window is between "(final) quiet window starts"
# and "(final) quiet window over", done when it says "all done (final)".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
B=paper_journal/benchmark/out
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }
regenerate() { bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"; }

say "(final) BeamNG on the missing refined runs"
( while sleep 3600; do regenerate; done ) &
hourly=$!
bash paper_journal/beamng/rerun_damage.sh refined_pure
kill $hourly

say "(final) quiet window starts"
python paper_journal/beamng/time_judge.py $B/keep_duration_phase $B/one_of_nested >> "$LOG" 2>&1 \
    || say "(final) time_judge FAILED"
say "(final) quiet window over"
regenerate
bash paper_journal/beamng/rerun_damage.sh swap_feedback
regenerate
say "all done (final)"
