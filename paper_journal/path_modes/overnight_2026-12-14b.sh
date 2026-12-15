#!/usr/bin/env bash
# Night of 2026-12-14, cut to about 8 hours (the laptop leaves in the morning), one job at a time:
# 1. feedback planning on the seven new examples, as out_journal_conf40k but at most WALL seconds per example
#    (DIVERSE_WALL), so an example may end with fewer than 50 plans
# 2. Frenetix on those plans (6 at a time, data only)
# 3. the base pipeline of all 14 examples again on an idle machine, default setting only, one simulation at a
#    time, into benchmark/out_idle, for the time panels
# BeamNG on the new feedback plans waits for a later night.
#
#     bash paper_journal/path_modes/overnight_2026-12-14b.sh [start time, default 23:30, "now"]
#
# Log: overnight_2026-12-14.log in the repository root, done when it says "all done (b)".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-14.log
FB=paper_journal/path_modes/out_journal_conf40k
B=paper_journal/benchmark/out
T=paper_journal/tuning/C/out
LONG=cr_scenarios/threelanes_long.xml
WALL=1800
BENCH_NEW="keep_scenario_scope keep_relational_distance speed_relative duration_nested one_of_first_impossible"
TUNED_NEW="keep_phase_scope keep_lane_modifier"
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

START=${1:-23:30}
if [ "$START" != now ]; then
    say "(b) waiting until $START"
    while [ "$(date +%s)" -lt "$(date -d "$START" +%s)" ]; do sleep 30; done    # survives a suspended clock
fi
say "(b) start"

for name in $BENCH_NEW $TUNED_NEW; do
    case " $TUNED_NEW " in *" $name "*) in=$T/$name/in ;; *) in=$B/$name/in ;; esac
    [ -s "$FB/rise_$name.json" ] && continue
    mkdir -p "$FB/rise_$name"
    path=0
    [ "$name" = one_of_first_impossible ] && path=1
    DIVERSE_PATH=$path DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_WALL=$WALL \
        DIVERSE_SAVE="$FB/rise_$name" timeout $((WALL + 600)) python -u paper_journal/path_modes/diverse.py \
        "$in/spec.osc" rise0.7 50 "$in/rule_injection.lp" 2> /dev/null | grep "^{" > "$FB/rise_$name.json"
    say "planned $name: $(head -c 300 "$FB/rise_$name.json")"
done

python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" --sim-jobs 6 \
    --only $BENCH_NEW >> "$LOG" 2>&1 || say "Frenetix FAILED"
ROADLOGIC_BENCH_OUT=$T python paper_journal/benchmark/run_rise.py --plans "$FB" --suffix conf40k --cr-scenario "$LONG" \
    --sim-jobs 6 --only $TUNED_NEW >> "$LOG" 2>&1 || say "Frenetix (round C) FAILED"
say "Frenetix done"

export ROADLOGIC_BENCH_CONFIGS=default
ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle python paper_journal/benchmark/run_benchmark.py --workers 1 \
    --sim-jobs 1 --only exp_001 exp_002 exp_003 exp_004 exp_005 exp_006 exp_007 $BENCH_NEW >> "$LOG" 2>&1 \
    || say "base pipeline FAILED"
ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle ROADLOGIC_BENCH_SPECS=paper_journal/tuning/C/specs \
    python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 1 --only $TUNED_NEW >> "$LOG" 2>&1 \
    || say "base pipeline (round C) FAILED"
say "all done (b)"
