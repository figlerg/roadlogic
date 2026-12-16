#!/usr/bin/env bash
# Evening of 2026-12-16: the timed part of overnight_2026-12-16b.sh (feedback planning over all paths, idle base
# runs) during a break, with the BeamNG job of rerun_damage.sh conf40k_new paused for it. Then the rest of that
# job (one_of_first_impossible_conf40k, untimed) and from 22:00 the remainder of overnight_2026-12-16b.sh.
#
#     bash paper_journal/path_modes/overnight_2026-12-16c.sh
#
# Log: overnight_2026-12-16.log in the repository root.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

say "(c) part a now"
OVERNIGHT_PART=a bash paper_journal/path_modes/overnight_2026-12-16b.sh now
say "(c) BeamNG: the rest of one_of_first_impossible_conf40k"
python paper_journal/beamng/run_beamng.py paper_journal/benchmark/out/one_of_first_impossible_conf40k --skip-done \
    --results paper_journal/beamng/beamng_2026-12-10_conf40k_new.jsonl >> rerun_damage.log 2>&1 \
    || say "(c) BeamNG one_of_first_impossible_conf40k FAILED"
say "(c) part b from 22:00"
bash paper_journal/path_modes/overnight_2026-12-16b.sh 22:00
