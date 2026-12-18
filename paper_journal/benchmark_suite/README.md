# Benchmark of the TCPS paper

Every OpenSCENARIO DSL specification the evaluation runs, named after its number and name in the paper.
The files are copies of the specifications the runs used, made by `collect_suite.sh`.

| File | In the paper | Source |
|---|---|---|
| `001_follow.osc` to `007_dodge_obstacle.osc` | the seven scenarios of the HSCC paper (Fig. 7, 8, 10, Table 1) | `benchmark/specs_paper/exp_00k.osc` |
| `008_running_example.osc` | Running example, Listing 2, Fig. 5 and 6 | `benchmark/specs/keep_duration_phase.osc` |
| `009_keep_one_behavior.osc` | Keep, one behavior | `tuning/C/specs/keep_phase_scope.osc` |
| `010_keep_on_a_gap.osc` | Keep on a gap | `benchmark/specs/keep_relational_distance.osc` |
| `011_relative_speed.osc` | Relative speed | `benchmark/specs/speed_relative.osc` |
| `012_nested_durations.osc` | Nested durations | `benchmark/specs/duration_nested.osc` |
| `013_one_of_both_possible.osc` | One_of, both possible | `benchmark/specs/one_of_nested.osc` |
| `014_one_of_first_impossible.osc` | One_of, first impossible | `benchmark/specs/one_of_first_impossible.osc` |
| `inconsistent_direct.osc`, `inconsistent_parallel.osc`, `inconsistent_nonlocal.osc`, `inconsistent_duration.osc` | the four inconsistent specifications (Sec. 4) | `benchmark/specs/keep_inconsistent_*.osc`, `duration_conflict_unsat.osc` |

001 to 007 are HSCC's scenarios written in pure OpenSCENARIO DSL. Where HSCC added hand-written ASP rules
(004, 005, 007), they use `keep` and start modifiers instead (see the header of each file). All three
strategies run on these files. The refined strategy plans HSCC's 50 sampled parameter instances per scenario
(`experiments_src/exp_00k_b/out/partitions`) on them.
009 is the variant of tuning round C (`paper_journal/tuning`), which bounds ego's two phases to 3 to 6 s. The
version in `benchmark/specs` without these bounds is not in the paper. Specifications that are not in the paper
are in `benchmark/specs/archive`.

## Rerunning

All commands run from the repository root with the virtual environment active.

| Strategy | Command | Results |
|---|---|---|
| base, Frenetix | `python paper_journal/benchmark/run_benchmark.py --only exp_001 ... exp_007 keep_duration_phase keep_relational_distance speed_relative duration_nested one_of_nested one_of_first_impossible` | `benchmark/out/<name>` |
| base, Frenetix, 009 | `ROADLOGIC_BENCH_SPECS=paper_journal/tuning/C/specs ROADLOGIC_BENCH_OUT=paper_journal/tuning/C/out python paper_journal/benchmark/run_benchmark.py --only keep_phase_scope` | `tuning/C/out/<name>` |
| refined, Frenetix | `ROADLOGIC_REFINED_PURE=1 ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_refined_pure python paper_journal/benchmark/run_benchmark.py --workers 1 --only exp_001_b ... exp_007_b` | `benchmark/out_refined_pure/exp_00k_b` |
| feedback, planning and Frenetix | `bash paper_journal/path_modes/rise_conf40k.sh`, then `conf40k_sims.sh` (new examples: `overnight_2026-12-14b.sh`, and `overnight_2026-12-16b.sh` for the examples with several automaton paths, whose plans are split over the paths) | `benchmark/out/<name>_conf40k` |
| all strategies, BeamNG.tech | `bash paper_journal/beamng/rerun_damage.sh plain conf40k conf40k_new swap refined_pure` | `sim_beamng/` in each result folder |
| inconsistency (RQ3) | `python paper_journal/benchmark/inconsistency.py` | `benchmark/inconsistency.json` |

The figures and tables are drawn from these results by the scripts in `paper_journal/plots` and collected by
`paper_journal/figures/collect_figures.sh`.
