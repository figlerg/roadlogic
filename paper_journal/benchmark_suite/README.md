# Benchmark of the TCPS paper

Every OpenSCENARIO DSL specification the evaluation runs, named after its number and name in the paper.
The files are copies of the specifications the runs used, made by `collect_suite.sh`.

| File | In the paper | Source |
|---|---|---|
| `001_follow.osc` to `007_dodge_obstacle.osc` | HSCC's seven scenarios (Fig. 7, 8, 10, Table 1) | `benchmark/specs_paper/exp_00k.osc` |
| `008_keep_whole_scenario.osc` | keep, whole scenario | `benchmark/specs/keep_scenario_scope.osc` |
| `009_keep_one_behavior.osc` | keep, one behavior | `tuning/C/specs/keep_phase_scope.osc` |
| `010_keep_lane_modifier.osc` | keep_lane() modifier | `tuning/C/specs/keep_lane_modifier.osc` |
| `011_keep_on_a_gap.osc` | keep on a gap | `benchmark/specs/keep_relational_distance.osc` |
| `012_relative_speed.osc` | relative speed | `benchmark/specs/speed_relative.osc` |
| `013_nested_durations.osc` | nested durations | `benchmark/specs/duration_nested.osc` |
| `014_one_of_first_impossible.osc` | one_of, first impossible | `benchmark/specs/one_of_first_impossible.osc` |
| `listing2_running_example.osc` | Listing 2, Fig. 5 and 6 | `benchmark/specs/keep_duration_phase.osc` |
| `rq3_direct.osc`, `rq3_parallel.osc`, `rq3_nonlocal.osc`, `rq3_duration.osc` | the inconsistent specifications of RQ3 | `benchmark/specs/keep_inconsistent_*.osc`, `duration_conflict_unsat.osc` |

001 to 007 are HSCC's scenarios written in pure OpenSCENARIO DSL. Where HSCC added hand-written ASP rules
(004, 005, 007), they use `keep` and start modifiers instead (see the header of each file). The refined
strategy reruns HSCC's own specifications and sampled parameters from `experiments_src/exp_00k_b`.
009 and 010 are the variants of tuning round C (`paper_journal/tuning`), which bound ego's two phases to
3 to 6 s. The versions in `benchmark/specs` without these bounds are not in the paper.
008 differs from the spec its run used only in a corrected comment.

## Rerunning

All commands run from the repository root with the virtual environment active.

| Strategy | Command | Results |
|---|---|---|
| base, Frenetix | `python paper_journal/benchmark/run_benchmark.py --only exp_001 ... exp_007 keep_scenario_scope keep_relational_distance speed_relative duration_nested one_of_first_impossible keep_duration_phase` | `benchmark/out/<name>` |
| base, Frenetix, 009 and 010 | `ROADLOGIC_BENCH_SPECS=paper_journal/tuning/C/specs ROADLOGIC_BENCH_OUT=paper_journal/tuning/C/out python paper_journal/benchmark/run_benchmark.py --only keep_phase_scope keep_lane_modifier` | `tuning/C/out/<name>` |
| refined, Frenetix | `python paper_journal/benchmark/run_benchmark.py --only exp_001_b ... exp_007_b` | `benchmark/out/exp_00k_b` |
| feedback, planning and Frenetix | `bash paper_journal/path_modes/rise_conf40k.sh`, then `conf40k_sims.sh` (new examples: `overnight_2026-12-14b.sh`) | `benchmark/out/<name>_conf40k` |
| all strategies, BeamNG.tech | `bash paper_journal/beamng/rerun_damage.sh plain variability conf40k conf40k_new` | `sim_beamng/` in each result folder |
| inconsistency (RQ3) | `python paper_journal/benchmark/inconsistency.py` | `benchmark/inconsistency.json` |

The figures and tables are drawn from these results by the scripts in `paper_journal/plots` and collected by
`paper_journal/figures/collect_figures.sh`.
