# What the journal results say

As PDF: [pdf/RESULTS_detailed.pdf](pdf/RESULTS_detailed.pdf). Rebuild with `bash paper_journal/render_docs.sh`.

A reading of the final results for writing the experiments chapter. All numbers come from saved
results: the benchmark of 2026-12-05 (`benchmark/out/`, tables in `plots/tables/paper_tables.md`),
BeamNG on the same plans (`beamng/beamng_2026-12-05_plain.jsonl`, `beamng/beamng_2026-12-06_variability_all.jsonl`)
and the exp_004_b rerun with a longer planning limit (`benchmark/out_exp004b_600s/`). Open points for
the text are in [PAPER_TODO.md](PAPER_TODO.md).

Figures (render with `python plots/compare_paper_figures.py` and `python plots/similarity_fig.py`):

| figure | file | replaces |
|---|---|---|
| base experiments, Frenetix | `plots/compare/journal/vanilla_combined.pdf` | HSCC Fig. 5 |
| variability experiments, Frenetix | `plots/compare/journal/fig8_variability_combined_outcome.pdf`, `..._log.pdf` with a log time axis | HSCC Fig. 8 |
| similarity heatmaps | `plots/similarity/fig7_similarity.pdf` | HSCC Fig. 7 |
| tables | `plots/tables/paper_tables.{md,tex}` | new |

In the outcome figures, plain blue is positive, hatched blue is positive with a skipped waypoint,
red cross hatch is positive with a collision, orange is negative, grey is no plan or timeout.

## RQ1: do the generated scenarios run and satisfy their specification?

**Frenetix, base strategy (10 plans each).** 64 of 70 runs positive. Every scenario plans in under
1 minute except exp_004 (319 s, HSCC 2731 s). exp_001 is 8/10 after its spec fix (see "Changes to
state" below). exp_007 is 7/10. exp_004 is 9/10, but all 9 skip a waypoint (hatched): Frenetix cannot
drive the plan exactly and the monitor accepts the run because the specification is still met.

**Frenetix, variability (one sampled instance per plan).** 218 of 291 planned runs positive. The
pattern matches HSCC: exp_006 50/50, exp_001_b 45/50, exp_002_b 37/50, exp_003_b 36/50, exp_007_b 26/39,
exp_005_b 23/44. exp_004_b is the outlier, see below.

**BeamNG on the same plans.** BeamNG is a second, physically simulated vehicle backend. On the
variability plans it gives 238 of 291 positive against Frenetix's 218. It is better on exp_004_b
(4 vs 1), exp_005_b (43 vs 23) and exp_007_b (39 vs 26), equal on exp_002_b and exp_006_b, and worse
on exp_001_b (37 vs 45) and exp_003_b (28 vs 36). The 13 exp_001_b negatives came with the strict
`left_of` fix (S1 in `CODE_REVIEW.md`): car1 changes lane first, ego follows 0.1 s later, and ego is
never strictly left of car1. They are true negatives that the old 1e-3 slack let through. So the verdicts depend on the vehicle model and
controller, but the generated scenarios are executable in both simulators, which is the claim.

On the base plans BeamNG gives 41 of 70: 0/10 on exp_005, 1/10 on exp_003 and exp_004. This is not a
contradiction to the variability numbers. The base strategy returns near copies of one plan (mean
similarity 1.00 on exp_005, 0.94 on exp_003, Fig. 7), so a plan that BeamNG crashes on is crashed on
10 times. With varied plans (exp_005_b) BeamNG passes 43 of 44. This is a direct argument for
diversity: 10 near-identical plans test one scenario, not ten.

**Collisions.** The monitor checks the specification, not safety, so a run in which two cars overlap
can be positive. We now check every simulated run for overlapping car outlines (4.9 x 1.9 m, every
0.1 s, `monitoring/collisions.py`) and mark positive runs with a collision in the figures. The check is
conservative: it uses outlines larger than the CommonRoad shapes and catches close cut-ins that
Frenetix itself does not report. Frenetix runs with a collision: exp_003 10/10, exp_007 8/10, exp_004
5/10, exp_002 3/10, the others 0. Variability: exp_005_b 36, exp_007_b 34, exp_002_b 27, exp_003_b 24,
exp_001_b 10, exp_004_b 6, exp_006_b 0. The cause is in the plans, not the simulator: the planner keeps
cars apart only at whole seconds, so a lane change can pass through a neighbour between two steps (see
threats).

**Timing.** Planning dominates. Variability planning is as fast as HSCC or faster on five experiments,
but slower on exp_007_b (1102 s vs 92 s) and exp_002_b (1083 s vs 830 s). The cause is known: plans
now end at their last goal, and proving that no such plan exists for an instance is slower. A fix
exists (branch `feature/plan-found`, about 8x faster) but changes which plans are sampled, so it is
kept for after the paper.

**exp_004_b.** With HSCC's 100 s planning limit per instance only 8 of 50 instances plan in time
(HSCC: 12), and 1 of them is positive (HSCC: 4 of 12). Planning got slower for this scenario. With
600 s per instance all 50 plan and 27 of 50 are positive. Report both.

## RQ2: are the generated scenarios different from each other?

Fig. 7 now has three rows, all from the current code and the benchmark's specs:

- **base**: HSCC's base strategy, every 60th model of one solver.
- **restarts**: HSCC's refined strategy, one restarted solver per randomly sampled instance (the
  variability plans of RQ1).
- **rise0.7**: new. One open solver. Each new plan must have footprint IoU at most 0.7 with every
  earlier plan, enforced as a constraint added to the running solver. When no plan is found within
  10000 solver conflicts, the bound is loosened by 0.1. Deterministic, no restarts.

Mean pairwise similarity (lower is more varied), number of plans in brackets:

| scenario | base | restarts | rise0.7 |
|---|---|---|---|
| 001 | 0.82 (10) | 0.60 (50) | 0.47 (50) |
| 002 | 1.00 (10) | 0.77 (50) | 0.67 (50) |
| 003 | 0.94 (10) | 0.78 (50) | 0.71 (50) |
| 004 | 0.98 (10) | 0.68 (8) | 0.67 (50) |
| 005 | 1.00 (10) | 0.83 (44) | 0.94 (50) |
| 006 | 0.79 (10) | 0.72 (50) | 0.47 (50) |
| 007 | 0.78 (10) | 0.53 (39) | 0.51 (50) |

The base strategy gives almost no variety (0.78 to 1.00). The reason is structural: at the shortest
plan length the overtake has thousands of plans but only 5 distinct footprints, they differ in speeds
that leave no trace in the occupancy grid (`path_modes/README.md`, finding 1). The restarts get their
variety from changing the model (start gap and driving constants). rise0.7 is
more varied than the restarts on exp_001 (0.47 vs 0.60), exp_002 (0.67 vs 0.77), exp_003 (0.71 vs 0.78)
and exp_006 (0.47 vs 0.72), about as varied on exp_004 and exp_007, where it also finds all 50 plans
(restarts: 8 and 39), and less varied on exp_005 (0.94 vs 0.83). It plans all 50 in 10 s (exp_006) to
1109 s (exp_004), against 73 s to 12685 s for the restarts (planning time of the variability
experiments, 100 s limit per instance). The rise times were measured with 4 jobs at a time, so they are
approximate. The similarities are exact, reruns give identical plans.

A likely reason for exp_005 (not checked): the footprint constraint makes plans differ in where the cars drive, and
in exp_005 the static obstacle leaves little room for that. The restarts vary the start gap and the
driving constants, which this scenario responds to.

rise0.7 is not used in the RQ1 benchmark. The benchmark keeps HSCC's strategies so its numbers compare
to the HSCC paper. rise0.7 is a separate result for RQ2 (the full study is `path_modes/README.md`).

**The rise0.7 plans in simulation** (Frenetix, defaults, `benchmark/run_rise.py`), positive runs out of
50 requested, against the restarts: 001 41 vs 45, 002 15 vs 37, 003 49 vs 36, 004 23 vs 1, 005 10 vs
23, 006 50 vs 50, 007 22 vs 26. In total 210 of 350 against 218 of 350. rise0.7 never fails to plan.
The restarts lose 42 runs on 004, 6 on 005 and 11 on 007 to timeouts or instances without a plan. Per
planned run, rise0.7 is only ahead on 003 and 004. Why it is much worse on 002 and 005 is not analysed
yet. BeamNG on the rise0.7 plans is running. Figure: `plots/result_bars/fig_variability.png`.

## RQ3 (new): keep, durations, and inconsistency detection

**New examples (10 plans each, Frenetix / BeamNG).** All plan in under 1 minute.

- Lane keeps: keep_scenario_scope 10/10 / 10/10, keep_lane_change_from_rest 10/10 / 10/10,
  keep_relational_distance 10/10 / 10/10, keep_lane_modifier 10/10 / 4/10, keep_phase_scope 9/10 / 4/10.
- Durations: duration_invocation and duration_nested 10/10 in both.
- Choices: one_of_nested and one_of_first_impossible 8/10 / 10/10. The second only plans because every
  path through the automaton is planned now.
- Speed: speed_relative 10/10 / 10/10. The speed targets are weak in Frenetix: reach_target 3/10,
  rampup 1/10, rampup timed 0/10, keep_speed_modifier 1/10. BeamNG passes reach_target and rampup
  10/10. Frame these as encoding and monitor examples whose simulation outcome depends on how well the
  simulator's controller tracks a target speed. The plans themselves are correct.

**Inconsistent specifications.** ASAM OpenSCENARIO DSL 2.2.0 (Sections 7.6.1 and 7.6.2.3) calls a
specification inconsistent if no trace satisfies it, gives contradicting keeps as the example and notes
that conflicts between parallel scenarios and non-local conflicts are harder to see. It gives no way to
detect them. Our encoding does: an unsatisfiable program is an inconsistent specification. All four
examples are reported as having no plan: two lane keeps on one car (0.2 s), a non-local conflict that
arises only over time (0.2 s), contradicting durations (1.6 s), and conflicting keeps on parallel
branches (366 s, the slow one, because every interleaving has to be ruled out).

## Changes to state upfront

- **exp_001 spec fix.** Ego's last phase gets `duration: [2s..5s]`. Without it the plan may change lane
  back within 1 s at 12 m/s, which no simulated car can drive. HSCC's 10/10 was a monitor bug: the old
  monitor accepted every run at t = 0.2 s, and ego never changed lane. Now 8/10 (base) and 45/50
  (variability), BeamNG 10/10 and 37/50.
- **Speed examples start from rest** (`speed(0mps, at: start)`) and their ramps have a duration. They are
  new examples, so this is a fix to our own specs.
- **Monitor and planner changes since HSCC** are listed with their effect in `benchmark/CHANGES.md`.
  The code review list is `CODE_REVIEW.md`. Its finding S1 (the monitor's `<` accepts equal values)
  changes no verdict in any saved run (`benchmark/strict_check.py`).

## Threats to validity

- Plans may change speed by 8 m/s per second, simulated cars manage about 4. Limiting the planner to 4
  helps most experiments but breaks exp_002, so it stays off.
- Every simulated car starts from rest, a plan may start at any speed.
- The planner keeps cars apart only at whole seconds (the source of most collisions), and nothing makes
  the last state of a plan safe to continue from.
- The planner's constants were tuned with Frenetix.
- With 10 sampled plans the success rates depend on which plans are drawn. The end-rule fix, which only
  reorders the solver's enumeration, moves Frenetix from 155 to 134 of 210 positive and BeamNG from 155
  to 165.
- The collision check uses fixed outlines and samples every 0.1 s. It is conservative, not a physics
  ground truth.
