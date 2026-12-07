#!/bin/bash
# BeamNG on the spec variants of the new examples (rounds A to C, Frenetix already run), about 15 minutes
# per example. Results: paper_journal/tuning/beamng_<date>.jsonl, traces in <round>/out/<example>/sim_beamng.
# Run from the repository root, on an idle machine:
#   nohup bash paper_journal/tuning/overnight_beamng.sh > paper_journal/tuning/overnight_beamng.log 2>&1 &
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate || exit 1
T=paper_journal/tuning
R=$T/beamng_$(date +%F).jsonl
for d in $T/C/out/keep_lane_modifier $T/C/out/keep_phase_scope \
         $T/A/out/speed_rampup_then_hold_timed $T/A/out/keep_speed_modifier $T/A/out/speed_rampup_then_hold \
         $T/B/out/speed_rampup_then_hold_timed $T/B/out/keep_speed_modifier $T/B/out/speed_reach_target; do
  echo "$(date +%T) $d"
  python paper_journal/beamng/run_beamng.py "$d" --skip-done --results "$R" || echo "FAILED $d"
done
echo "$(date +%T) all done"
