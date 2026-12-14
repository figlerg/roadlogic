#!/usr/bin/env bash
# Night of 2026-12-14, one job at a time on an otherwise idle machine, so the times are comparable.
#
# 1. feedback (rise0.7, cap 0.9, 40000 conflicts, as out_journal_conf40k) on the seven new examples, planning,
#    into out_journal_conf40k/rise_<example>. one_of_first_impossible plans along path 1, its first
#    alternative is impossible (DIVERSE_PATH)
# 2. Frenetix on those plans, into out/<example>_conf40k (tuning/C/out for the two round C examples)
# 3. the base pipeline of all 14 examples again, for idle times, into benchmark/out_idle, with one simulation
#    at a time (--sim-jobs 1) so a time per plan compares with BeamNG, which runs one plan at a time
# 4. BeamNG on the new feedback plans (rerun_damage.sh conf40k_new)
#
#     bash paper_journal/path_modes/overnight_2026-12-14.sh [start time, default 19:00, "now" to start at once]
#
# Log: overnight_2026-12-14.log in the repository root, done when it says "all done".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-14.log
FB=paper_journal/path_modes/out_journal_conf40k
B=paper_journal/benchmark/out
T=paper_journal/tuning/C/out
LONG=cr_scenarios/threelanes_long.xml
BENCH_NEW="keep_scenario_scope keep_relational_distance speed_relative duration_nested one_of_first_impossible"
TUNED_NEW="keep_phase_scope keep_lane_modifier"
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

START=${1:-19:00}
if [ "$START" != now ]; then
    say "waiting until $START"
    sleep $(( $(date -d "$START" +%s) - $(date +%s) > 0 ? $(date -d "$START" +%s) - $(date +%s) : 0 ))
fi
say "start"

# 1. planning
for name in $BENCH_NEW $TUNED_NEW; do
    case " $TUNED_NEW " in *" $name "*) in=$T/$name/in ;; *) in=$B/$name/in ;; esac
    [ -s "$FB/rise_$name.json" ] && continue
    mkdir -p "$FB/rise_$name"
    path=0
    [ "$name" = one_of_first_impossible ] && path=1
    DIVERSE_PATH=$path DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_SAVE="$FB/rise_$name" \
        timeout 14400 python -u paper_journal/path_modes/diverse.py "$in/spec.osc" rise0.7 50 "$in/rule_injection.lp" \
        2> /dev/null | grep "^{" > "$FB/rise_$name.json"
    say "planned $name: $(head -c 300 "$FB/rise_$name.json")"
done

# 2. Frenetix
python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" --sim-jobs 1 \
    --only $BENCH_NEW >> "$LOG" 2>&1 || say "Frenetix FAILED"
ROADLOGIC_BENCH_OUT=$T python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" \
    --sim-jobs 1 --only $TUNED_NEW >> "$LOG" 2>&1 || say "Frenetix (round C) FAILED"
say "Frenetix done"

# 3. base pipeline, idle times
ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle python paper_journal/benchmark/run_benchmark.py --workers 1 \
    --sim-jobs 1 --only exp_001 exp_002 exp_003 exp_004 exp_005 exp_006 exp_007 $BENCH_NEW >> "$LOG" 2>&1 \
    || say "base pipeline FAILED"
ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle ROADLOGIC_BENCH_SPECS=paper_journal/tuning/C/specs \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 1 --only $TUNED_NEW >> "$LOG" 2>&1 \
    || say "base pipeline (round C) FAILED"
say "base pipeline done"

# 4. BeamNG
bash paper_journal/beamng/rerun_damage.sh conf40k_new
say "BeamNG done: $(tail -1 rerun_damage.log)"
say "all done"
