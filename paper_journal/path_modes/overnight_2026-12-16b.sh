#!/usr/bin/env bash
# Night of 2026-12-16, replaces overnight_2026-12-16.sh. One job at a time, everything timed on an idle machine:
# 0. wait for the BeamNG job in progress (rerun_damage.sh conf40k_new), then move keep_scenario_scope's
#    folders to benchmark/out/archive
# 1. wait until the start time
# 2. feedback planning over every path of the automaton (plan_paths below) for the examples with more than one
#    path or none yet: keep_duration_phase, one_of_nested, keep_phase_scope (3 paths, parallel branches ending in
#    different orders), one_of_first_impossible (its first path has no plan). The single-path plans of the last
#    two move to out_journal_conf40k/single_path
# 3. the base pipeline of keep_duration_phase and one_of_nested, for the time panels (benchmark/out_idle)
# 4. the refined strategy on the pure OpenSCENARIO specs (ROADLOGIC_REFINED_PURE), HSCC's sampled instances, into
#    benchmark/out_refined_pure, each experiment planned alone and then simulated in Frenetix
#    then the same for the seven new examples on the samples six of HSCC's scenarios share (Frenetix only)
# 5. Frenetix on the new feedback plans (one_of_first_impossible only if its plans changed, checked in 2.)
# 6. BeamNG: the base plans of the swapped examples, the refined plans, the new feedback plans, the figures
#    redrawn after each (plots/regenerate_results.sh) and every hour during the refined plans
#
#     bash paper_journal/path_modes/overnight_2026-12-16b.sh [start time, default 22:00, "now"]
#
# With OVERNIGHT_PART=a it stops after 3., a second call skips what is done (overnight_2026-12-16c.sh).
#
# Log: overnight_2026-12-16.log in the repository root, done when it says "all done (b)".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-16.log
FB=paper_journal/path_modes/out_journal_conf40k
B=paper_journal/benchmark/out
T=paper_journal/tuning/C/out
LONG=cr_scenarios/threelanes_long.xml
WALL=1800
N=50
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

plan_paths() {   # plan_paths NAME IN PATHS: feedback planning of IN/spec.osc into $FB/rise_NAME, N plans over PATHS
    # paths, shortest first. Each path gets an even share of the plans still missing, so a path without plans
    # passes its share on. merge_paths.py joins them, times summed.
    local name=$1 in=$2 paths=$3 k left=$N share got parts=()
    [ -s "$FB/rise_$name.json" ] && return 0
    for ((k = 0; k < paths; k++)); do
        share=$(( (left + paths - k - 1) / (paths - k) ))
        local out="$FB/rise_${name}_path$k"
        mkdir -p "$out"
        DIVERSE_PATH=$k DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_WALL=$WALL \
            DIVERSE_SAVE="$out" timeout $((WALL + 600)) python -u paper_journal/path_modes/diverse.py \
            "$in/spec.osc" rise0.7 "$share" "$in/rule_injection.lp" 2> /dev/null | grep "^{" > "$out.json"
        if [ ! -s "$out.json" ]; then        # no plan on this path: diverse.py exits without a summary
            echo "{\"n\": $share, \"plans\": 0, \"seconds\": 0, \"per_plan\": [], \"mean_similarity\": null}" > "$out.json"
            say "$name path $k: no plan (time not recorded by diverse.py)"
        fi
        got=$(python -c "import json; print(json.load(open('$out.json'))['plans'])")
        left=$((left - got))
        parts+=("$out")
        say "planned $name path $k: $got of $share, $(head -c 160 "$out.json")"
    done
    python paper_journal/path_modes/merge_paths.py "$FB/rise_$name" "${parts[@]}" >> "$LOG" 2>&1 || say "merge $name FAILED"
}

say "(b) waiting for rerun_damage.sh conf40k_new"
while ps -eo args | grep -q "[r]erun_damage.sh conf40k_new"; do sleep 60; done
mkdir -p $B/archive $FB/single_path
for d in keep_scenario_scope keep_scenario_scope_conf40k; do
    [ -d $B/$d ] && { mv $B/$d $B/archive/ || say "could not archive $d"; }
done
for name in keep_phase_scope one_of_first_impossible; do
    # once only: a second call would move the plans over every path instead
    [ -f "$FB/rise_$name.json" ] && [ ! -d "$FB/single_path/rise_$name" ] && \
        mv "$FB/rise_$name" "$FB/rise_$name.json" $FB/single_path/
done
say "(b) BeamNG job done, keep_scenario_scope archived, single-path plans moved"

START=${1:-22:00}
if [ "$START" != now ]; then
    say "(b) waiting until $START"
    while [ "$(date +%s)" -lt "$(date -d "$START" +%s)" ]; do sleep 30; done    # survives a suspended clock
fi
say "(b) start"

plan_paths keep_duration_phase $B/keep_duration_phase/in 1
plan_paths one_of_nested $B/one_of_nested/in 2
plan_paths keep_phase_scope $T/keep_phase_scope/in 3
plan_paths one_of_first_impossible $B/one_of_first_impossible/in 2
python -c "
import glob, pickle, sys
key = lambda f: str(sorted(pickle.load(open(f, 'rb')).holds, key=str))
new, old = (sorted(glob.glob(d + '/*.pkl')) for d in ('$FB/rise_one_of_first_impossible', '$FB/single_path/rise_one_of_first_impossible'))
sys.exit(len(new) != len(old) or any(key(a) != key(b) for a, b in zip(new, old)))" \
    && say "one_of_first_impossible: same plans as the single-path run, its simulations stay" \
    || say "one_of_first_impossible: plans DIFFER from the single-path run, simulate it again by hand"
say "feedback planning done"

ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 1 --skip-done \
    --only keep_duration_phase one_of_nested >> "$LOG" 2>&1 || say "base pipeline FAILED"
say "idle base pipeline done"
[ "${OVERNIGHT_PART:-}" = a ] && { say "part a done"; exit 0; }

ROADLOGIC_REFINED_PURE=1 ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_refined_pure \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 6 \
    --only exp_001_b exp_002_b exp_003_b exp_004_b exp_005_b exp_006_b exp_007_b >> "$LOG" 2>&1 \
    || say "refined (pure) FAILED"
say "refined (pure) done"

# the refined strategy on the new examples: HSCC's shared samples without their placement of car1 (run_benchmark.py
# NEW_SAMPLES), Frenetix only (Fig. 10 shows the conference scenarios), for the similarity figure and Table 1
R=paper_journal/benchmark/out_refined_pure
ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=$R python paper_journal/benchmark/run_benchmark.py --workers 1 \
    --sim-jobs 6 --skip-done --only keep_duration_phase_b keep_relational_distance_b speed_relative_b duration_nested_b \
    one_of_nested_b one_of_first_impossible_b >> "$LOG" 2>&1 || say "refined (new) FAILED"
ROADLOGIC_BENCH_CONFIGS=default ROADLOGIC_BENCH_OUT=$R ROADLOGIC_BENCH_SPECS=paper_journal/tuning/C/specs \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 6 --skip-done --only keep_phase_scope_b \
    >> "$LOG" 2>&1 || say "refined (new, round C) FAILED"
say "refined (new) done"
bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"

python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" --sim-jobs 6 \
    --only keep_duration_phase one_of_nested >> "$LOG" 2>&1 || say "Frenetix FAILED"
ROADLOGIC_BENCH_OUT=$T python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" \
    --sim-jobs 6 --only keep_phase_scope >> "$LOG" 2>&1 || say "Frenetix (round C) FAILED"
say "Frenetix done, BeamNG"
regenerate() { bash paper_journal/plots/regenerate_results.sh >> "$LOG" 2>&1 || say "figures FAILED"; }
regenerate

# BeamNG in the order the paper needs it: the base plans of the two new examples (Fig. 7), the refined plans
# (Fig. 10, with the figures redrawn every hour meanwhile), the feedback plans of the new examples (no figure)
bash paper_journal/beamng/rerun_damage.sh swap_base
regenerate
( while sleep 3600; do regenerate; done ) &
hourly=$!
bash paper_journal/beamng/rerun_damage.sh refined_pure
kill $hourly
regenerate
bash paper_journal/beamng/rerun_damage.sh swap_feedback
regenerate
say "all done (b)"
