#!/usr/bin/env bash
# The paper's benchmark in one folder: every specification the evaluation runs, named after its number and
# name in the paper. Copies only, from the files the runs used, so a copy never drifts from its source.
#
#     bash paper_journal/benchmark_suite/collect_suite.sh
cd "$(dirname "$0")/../.." || exit 1
OUT=paper_journal/benchmark_suite
S=paper_journal/benchmark/specs
P=paper_journal/benchmark/specs_paper
C=paper_journal/tuning/C/specs       # 009 and 010 ran with ego's phases bounded to 3 to 6 s (tuning round C)

put() { cp "$1" "$OUT/$2" || exit 1; }

# HSCC's seven scenarios in pure OpenSCENARIO (base and feedback strategy, Fig. 7, 8, 10, Table 1)
put $P/exp_001.osc  001_follow.osc
put $P/exp_002.osc  002_overtake.osc
put $P/exp_003.osc  003_overtake_3rd_actor.osc
put $P/exp_004.osc  004_overtake_fixed_lane.osc
put $P/exp_005.osc  005_overtake_obstacle.osc
put $P/exp_006.osc  006_change_lane.osc
put $P/exp_007.osc  007_dodge_obstacle.osc
# the new examples (Fig. 7, Table 1)
put $S/keep_scenario_scope.osc       008_keep_whole_scenario.osc
put $C/keep_phase_scope.osc          009_keep_one_behavior.osc
put $C/keep_lane_modifier.osc        010_keep_lane_modifier.osc
put $S/keep_relational_distance.osc  011_keep_on_a_gap.osc
put $S/speed_relative.osc            012_relative_speed.osc
put $S/duration_nested.osc           013_nested_durations.osc
put $S/one_of_first_impossible.osc   014_one_of_first_impossible.osc
# the running example (Listing 2, Fig. 5, 6)
put $S/keep_duration_phase.osc       listing2_running_example.osc
# the inconsistent specifications (RQ3 table)
put $S/keep_inconsistent_direct.osc    rq3_direct.osc
put $S/keep_inconsistent_parallel.osc  rq3_parallel.osc
put $S/keep_inconsistent_nonlocal.osc  rq3_nonlocal.osc
put $S/duration_conflict_unsat.osc     rq3_duration.osc
ls $OUT/*.osc | wc -l
