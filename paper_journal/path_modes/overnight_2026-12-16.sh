#!/usr/bin/env bash
# Night of 2026-12-16: the data for the two examples swapped into the paper, keep_duration_phase (the running
# example) and one_of_nested, in place of keep_scenario_scope and keep_lane_modifier. One job at a time:
# 0. wait for the BeamNG job in progress (rerun_damage.sh conf40k_new), then move keep_scenario_scope's
#    folders to benchmark/out/archive
# 1. wait until the start time, so the planning times below come from an idle machine
# 2. feedback planning as for the other new examples (overnight_2026-12-14b.sh). one_of_nested has two
#    possible paths and diverse.py plans along one, so each path gets 25 plans (the planner's own share rule)
#    and merge_paths.py joins them
# 3. the base pipeline of both on the idle machine, for the time panels (benchmark/out_idle)
# 4. Frenetix on the feedback plans (data only)
# 5. BeamNG on the base and feedback plans of both (rerun_damage.sh swap)
#
#     bash paper_journal/path_modes/overnight_2026-12-16.sh [start time, default 22:00, "now"]
#
# Log: overnight_2026-12-16.log in the repository root, done when it says "all done".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
FB=paper_journal/path_modes/out_journal_conf40k
B=paper_journal/benchmark/out
LONG=cr_scenarios/threelanes_long.xml
WALL=1800
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }
plan() {    # plan NAME FOLDER N PATH: feedback planning of benchmark/out/NAME along one path into FOLDER
    local in=$B/$1/in
    [ -s "$2.json" ] && return 0
    mkdir -p "$2"
    DIVERSE_PATH=$4 DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_WALL=$WALL \
        DIVERSE_SAVE="$2" timeout $((WALL + 600)) python -u paper_journal/path_modes/diverse.py \
        "$in/spec.osc" rise0.7 "$3" "$in/rule_injection.lp" 2> /dev/null | grep "^{" > "$2.json"
    say "planned $1 path $4: $(head -c 200 "$2.json")"
}

say "waiting for rerun_damage.sh conf40k_new"
while ps -eo args | grep -q "[r]erun_damage.sh conf40k_new"; do sleep 60; done
mkdir -p $B/archive
for d in keep_scenario_scope keep_scenario_scope_conf40k; do
    [ -d $B/$d ] && { mv $B/$d $B/archive/ || say "could not archive $d"; }
done
say "BeamNG job done, keep_scenario_scope archived"

START=${1:-22:00}
if [ "$START" != now ]; then
    say "waiting until $START"
    while [ "$(date +%s)" -lt "$(date -d "$START" +%s)" ]; do sleep 30; done    # survives a suspended clock
fi
say "start"

plan keep_duration_phase "$FB/rise_keep_duration_phase" 50 0
plan one_of_nested "$FB/rise_one_of_nested_path0" 25 0
plan one_of_nested "$FB/rise_one_of_nested_path1" 25 1
[ -s "$FB/rise_one_of_nested.json" ] || python paper_journal/path_modes/merge_paths.py "$FB/rise_one_of_nested" \
    "$FB/rise_one_of_nested_path0" "$FB/rise_one_of_nested_path1" >> "$LOG" 2>&1 || say "merge FAILED"
say "planning done"

ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 1 \
    --only keep_duration_phase one_of_nested >> "$LOG" 2>&1 || say "base pipeline FAILED"
say "idle base pipeline done"

python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" --sim-jobs 6 \
    --only keep_duration_phase one_of_nested >> "$LOG" 2>&1 || say "Frenetix FAILED"
say "Frenetix done, BeamNG"

bash paper_journal/beamng/rerun_damage.sh swap
say "all done"
