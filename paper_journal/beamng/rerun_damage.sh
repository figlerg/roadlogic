#!/usr/bin/env bash
# BeamNG on every plan the paper's figures use, once, with the damage sensor (collisions from contacts()).
#
#     bash paper_journal/beamng/rerun_damage.sh [GROUP...]
#
# GROUP is plain, variability or rise, all three in that order by default (a restart only needs the rest),
# or conf40k (the plans of path_modes/rise_conf40k.sh), conf40k_new (the new examples) swap (the two examples
# swapped in on 2026-12-16) or refined_pure (the refined strategy on the pure specs), never by default.
# Order: the base plans and the seven new examples (two with the round C specs), the variability plans, the
# rise0.7 plans (last, they may be regenerated with a capped bound). The earlier results (collisions from car outlines) are kept, each sim_beamng/ is moved to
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
CONF40K="$O/exp_001_conf40k $O/exp_002_conf40k $O/exp_003_conf40k $O/exp_004_conf40k $O/exp_005_conf40k
         $O/exp_006_conf40k $O/exp_007_conf40k"
CONF40K_NEW="$O/keep_scenario_scope_conf40k $T/keep_phase_scope_conf40k $T/keep_lane_modifier_conf40k
             $O/keep_relational_distance_conf40k $O/speed_relative_conf40k $O/duration_nested_conf40k
             $O/one_of_first_impossible_conf40k"
# the two examples that replaced keep_scenario_scope and keep_lane_modifier on 2026-12-16, base and feedback
SWAP="$O/keep_duration_phase $O/one_of_nested $O/keep_duration_phase_conf40k $O/one_of_nested_conf40k
      $T/keep_phase_scope_conf40k"
SWAP_BASE="$O/keep_duration_phase $O/one_of_nested"
SWAP_FEEDBACK="$O/keep_duration_phase_conf40k $O/one_of_nested_conf40k $T/keep_phase_scope_conf40k"
# the refined strategy on the pure OpenSCENARIO specs (run_benchmark.py with ROADLOGIC_REFINED_PURE=1)
R=paper_journal/benchmark/out_refined_pure
REFINED_PURE="$R/exp_001_b $R/exp_002_b $R/exp_003_b $R/exp_004_b $R/exp_005_b $R/exp_006_b $R/exp_007_b"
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
    # the rise folders are made new by run_rise.py, so their sim_beamng/ already has the new results
    # only the groups rerun from the outline era keep their old results aside, the later groups resume in place
    case "$name" in plain|variability|swap) keep_old "$@" ;; esac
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

WANTED=${*:-plain variability rise}
wants() { [[ " $WANTED " == *" $1 "* ]]; }

say "start ($WANTED)"
wants plain && group plain $PLAIN
wants variability && group variability $VARIABILITY
# the rise plans are regenerated by paper_journal/path_modes/rise_capped.sh, wait for it (at most 24 hours)
wants rise && for wait in $(seq 1 288); do
    grep -q "all done" rise_capped.log 2> /dev/null && break
    [ "$wait" = 1 ] && say "rise: waiting for rise_capped.sh"
    sleep 300
done
wants rise && group rise $RISE
# the conf40k plans (path_modes/rise_conf40k.sh), only when asked for: bash rerun_damage.sh conf40k
wants conf40k && group conf40k $CONF40K
# the feedback plans of the seven new examples (path_modes/overnight_2026-12-14.sh): bash rerun_damage.sh conf40k_new
wants conf40k_new && group conf40k_new $CONF40K_NEW
# the swapped-in examples (path_modes/overnight_2026-12-16.sh): bash rerun_damage.sh swap
wants swap && group swap $SWAP
# the same in two parts: the base plans (Fig. 7) and the feedback plans (no paper figure)
wants swap_base && group swap_base $SWAP_BASE
wants swap_feedback && group swap_feedback $SWAP_FEEDBACK
wants refined_pure && group refined_pure $REFINED_PURE
say "all done"
