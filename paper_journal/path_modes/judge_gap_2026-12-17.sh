#!/usr/bin/env bash
# Times BeamNG's instrumentation and monitoring (beamng/time_judge.py) for the two swapped-in examples on an idle
# machine, in the gap between the refined BeamNG runs and the last BeamNG stage of resume_2026-12-17.sh: when
# rerun_damage.sh swap_feedback starts, it is stopped, the timing runs alone, the figures are redrawn and
# swap_feedback runs again (it skips nothing it has not done).
#
#     bash paper_journal/path_modes/judge_gap_2026-12-17.sh
#
# Log: overnight_2026-12-16.log in the repository root.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
B=paper_journal/benchmark/out
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }
pid_of() { ps -eo pid,args | awk -v p="$1" 'index($0, p) && !index($0, "awk") {print $1; exit}'; }

say "(judge) waiting for the refined BeamNG runs"
until [ -n "$(pid_of 'rerun_damage.sh swap_feedback')" ]; do
    [ -z "$(pid_of 'resume_2026-12-17.sh')" ] && break      # resume ended some other way
    sleep 10
done
p=$(pid_of 'rerun_damage.sh swap_feedback')
if [ -n "$p" ]; then
    pkill -P "$p"; kill "$p"
    sleep 5
    /mnt/c/Windows/System32/taskkill.exe /IM BeamNG.tech.x64.exe /F > /dev/null 2>&1
    say "(judge) held back swap_feedback"
fi
while [ -n "$(pid_of 'resume_2026-12-17.sh')" ]; do sleep 10; done

python paper_journal/beamng/time_judge.py $B/keep_duration_phase $B/one_of_nested >> "$LOG" 2>&1 \
    || say "(judge) time_judge FAILED"
say "(judge) timed keep_duration_phase and one_of_nested"
bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"
bash paper_journal/beamng/rerun_damage.sh swap_feedback
bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"
say "all done (judge)"
