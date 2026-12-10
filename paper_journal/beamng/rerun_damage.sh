#!/usr/bin/env bash
# BeamNG on every plan the paper's figures use, once, with the damage sensor (collisions from contacts()).
#
#     bash paper_journal/beamng/rerun_damage.sh
#
# Order: the rise0.7 plans, the base plans and the seven new examples (two with the round C specs), the
# variability plans. The earlier results (collisions from car outlines) are kept, each sim_beamng/ is moved to
# sim_beamng_outline/ before its first run. A group is restarted with --skip-done when run_beamng.py exits
# with scenarios missing, or when it writes no file for 20 minutes (BeamNG can hang after a disconnect).
# Log: rerun_damage.log in the repository root. Results: paper_journal/beamng/beamng_2026-12-10_<group>.jsonl
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
O=paper_journal/benchmark/out
T=paper_journal/tuning/C/out
LOG=rerun_damage.log
TASKKILL=/mnt/c/Windows/System32/taskkill.exe

RISE="$O/exp_001_rise $O/exp_002_rise $O/exp_003_rise $O/exp_004_rise $O/exp_005_rise $O/exp_006_rise $O/exp_007_rise"
PLAIN="$O/exp_001 $O/exp_002 $O/exp_003 $O/exp_004 $O/exp_005 $O/exp_006 $O/exp_007 $O/keep_scenario_scope
       $T/keep_phase_scope $T/keep_lane_modifier $O/keep_relational_distance $O/speed_relative $O/duration_nested
       $O/one_of_first_impossible"
VARIABILITY="$O/exp_001_b $O/exp_002_b $O/exp_003_b $O/exp_004_b $O/exp_005_b $O/exp_006_b $O/exp_007_b"

say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

missing() {    # plans without a BeamNG run yet, plus experiments whose summary does not cover all plans
    local n=0 exp m plans
    for exp in "$@"; do
        plans=0
        for m in "$exp"/serialized_models/*.pkl; do
            m=$(basename "$m" .pkl)
            plans=$((plans + 1))
            [ -f "$exp/sim_beamng/scenario_$m/simulation_00001/executed_scenario.xml" ] || n=$((n + 1))
        done
        python -c "import json, sys; sys.exit(json.load(open('$exp/sim_beamng/summary_log.json'))['total_runs'] != $plans)" \
            2> /dev/null || n=$((n + 1))
    done
    echo "$n"
}

keep_old() {   # the outline results stay next to the new ones
    local exp
    for exp in "$@"; do
        if [ -d "$exp/sim_beamng" ] && [ ! -d "$exp/sim_beamng_outline" ]; then
            mv "$exp/sim_beamng" "$exp/sim_beamng_outline" || exit 1
        fi
    done
}

group() {      # group NAME EXPERIMENTS...: run until nothing is missing, at most 8 starts
    local name=$1 try pid newest dirs
    shift
    keep_old "$@"
    for try in 1 2 3 4 5 6 7 8; do
        [ "$(missing "$@")" = 0 ] && break
        say "$name: start $try, $(missing "$@") plans to run"
        python paper_journal/beamng/run_beamng.py "$@" --skip-done \
            --results "paper_journal/beamng/beamng_2026-12-10_$name.jsonl" >> "$LOG" 2>&1 &
        pid=$!
        while kill -0 "$pid" 2>/dev/null; do
            sleep 300
            dirs=$(for e in "$@"; do [ -d "$e/sim_beamng" ] && echo "$e/sim_beamng"; done)
            newest=$(find $dirs -newermt "-20 minutes" -type f 2>/dev/null | head -1)
            if kill -0 "$pid" 2>/dev/null && [ -z "$newest" ]; then
                say "$name: no file written for 20 minutes, restarting"
                kill "$pid"
                sleep 5
                "$TASKKILL" /IM BeamNG.tech.x64.exe /F > /dev/null 2>&1
                sleep 10
            fi
        done
    done
    say "$name: done, $(missing "$@") plans without a run"
}

say "start"
group rise $RISE
group plain $PLAIN
group variability $VARIABILITY
say "all done"
