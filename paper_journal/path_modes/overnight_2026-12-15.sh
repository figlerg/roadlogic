#!/usr/bin/env bash
# Night of 2026-12-15, one job at a time on an otherwise idle machine, stopped cleanly at the end time:
# 1. BeamNG's instrumentation and monitoring times for the ten experiments time_judge.py has not timed on an
#    idle machine yet (exp_005..007_conf40k, the seven variability runs), one trace at a time
# 2. BeamNG on the feedback plans of the seven new examples (rerun_damage.sh conf40k_new), resumable: a later
#    night continues with the plans that have no run yet
#
#     bash paper_journal/path_modes/overnight_2026-12-15.sh [start, default 23:00] [end, default 07:00]
#
# Log: overnight_2026-12-15.log in the repository root, done when it says "all done" or "stopped at the end time".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-15.log
B=paper_journal/benchmark/out
TASKKILL=/mnt/c/Windows/System32/taskkill.exe
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

START=${1:-23:00}
END=${2:-07:00}
say "waiting until $START, stopping at $END"
while [ "$(date +%s)" -lt "$(date -d "$START" +%s)" ]; do sleep 30; done    # checks the clock, survives sleep
end_at=$(date -d "$END" +%s)
[ "$end_at" -le "$(date +%s)" ] && end_at=$(date -d "tomorrow $END" +%s)
say "start"

left() { echo $(( end_at - $(date +%s) )); }

until_end() {   # run a command in its own process group, stop the whole group at the end time
    setsid "$@" &
    local pid=$!
    while kill -0 "$pid" 2> /dev/null; do
        if [ "$(left)" -le 0 ]; then
            kill -TERM -- -"$pid" 2> /dev/null
            sleep 10
            kill -KILL -- -"$pid" 2> /dev/null
            break
        fi
        sleep 20
    done
    wait "$pid" 2> /dev/null
}

until_end python paper_journal/beamng/time_judge.py --jobs 1 \
    $B/exp_005_conf40k $B/exp_006_conf40k $B/exp_007_conf40k \
    $B/exp_001_b $B/exp_002_b $B/exp_003_b $B/exp_004_b $B/exp_005_b $B/exp_006_b $B/exp_007_b >> "$LOG" 2>&1
say "BeamNG timing done or stopped"

if [ "$(left)" -gt 600 ]; then
    until_end bash paper_journal/beamng/rerun_damage.sh conf40k_new
    say "BeamNG on the new feedback plans: $(tail -1 rerun_damage.log)"
fi
"$TASKKILL" /IM BeamNG.tech.x64.exe /F > /dev/null 2>&1
[ "$(left)" -le 0 ] && say "stopped at the end time" || say "all done"
