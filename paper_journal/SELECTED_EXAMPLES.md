# New examples for the paper: proposed selection

As PDF: [pdf/SELECTED_EXAMPLES.pdf](pdf/SELECTED_EXAMPLES.pdf). Rebuild with `bash paper_journal/render_docs.sh`.

Seven examples that drive in simulation, one per feature, plus the four inconsistent specifications
(planning only). Results: positive runs out of 10, Frenetix (defaults) and BeamNG on the same plans.
"d" counts positives in which a car skipped a waypoint. All of them have a 10/10 or near in both
simulators.

## The seven

| # | example | feature it shows | Frenetix | BeamNG | spec |
|---|---|---|---|---|---|
| 1 | keep_scenario_scope | `keep` for the whole scenario: car1 holds lane 2 while ego overtakes | 10/10 | 10/10 | [spec](benchmark/specs/keep_scenario_scope.osc) |
| 2 | keep_phase_scope | `keep` scoped to one behavior: car1 changes lane, then holds lane 2 only during A1 | 10/10 (3 d) | 10/10 | [spec](tuning/C/specs/keep_phase_scope.osc) * |
| 3 | keep_lane_modifier | modifier sugar: `keep_lane()` desugars to a `keep` | 10/10 (6 d) | 10/10 | [spec](tuning/C/specs/keep_lane_modifier.osc) * |
| 4 | keep_relational_distance | relational invariant: `keep(car1.space_gap(ego, longitudinal) in [5m..100m])` | 10/10 | 10/10 | [spec](benchmark/specs/keep_relational_distance.osc) |
| 5 | speed_relative | speed: `speed(faster_than: car1, at: end)` | 10/10 | 10/10 | [spec](benchmark/specs/speed_relative.osc) |
| 6 | duration_nested | durations on two nested levels, a serial of two timed parallels | 10/10 (5 d) | 10/10 | [spec](benchmark/specs/duration_nested.osc) |
| 7 | one_of_first_impossible | `one_of` whose first alternative is impossible: only planning every path finds a plan | 8/10 | 10/10 | [spec](benchmark/specs/one_of_first_impossible.osc) |

![results of the seven, next to HSCC's examples](plots/result_bars/fig_examples.png)

Right panel: the seven. Bar colour is who drove (Frenetix blue, BeamNG orange), length is positive
runs: solid when clean, light when a car skipped a waypoint, hatched when two cars collided, grey not
positive. Left panel, for comparison: HSCC's examples on the same code.

\* Round C of the spec tuning: ego's two phases get `duration: [3s..6s]` and ego is behind car1 at
the end of A, so it no longer changes lane right beside car1. The benchmark versions gave 9/10 and
10/10 in Frenetix but 4/10 in BeamNG. Adopting them means copying the two specs to
`benchmark/specs/` (results from `tuning/C/out/` and `tuning/beamng_2026-12-09.jsonl`).

## The inconsistent specifications (no plan exists)

| example | the contradiction | time to "no plan" | spec |
|---|---|---|---|
| keep_inconsistent_direct | two lane keeps on one car | 0.2 s | [spec](benchmark/specs/keep_inconsistent_direct.osc) |
| keep_inconsistent_parallel | conflicting keeps on parallel branches (7.6.2.3 "less obvious") | 366 s | [spec](benchmark/specs/keep_inconsistent_parallel.osc) |
| keep_inconsistent_nonlocal | impossible only through the interplay over time | 0.2 s | [spec](benchmark/specs/keep_inconsistent_nonlocal.osc) |
| duration_conflict_unsat | two segments of at least 3 s inside 5 s | 1.6 s | [spec](benchmark/specs/duration_conflict_unsat.osc) |

## Left out, and why

| example | Frenetix | BeamNG | why |
|---|---|---|---|
| keep_lane_change_from_rest | 10/10 | 10/10 | good, but shows the same as keep_phase_scope. Reserve |
| duration_invocation | 10/10 | 10/10 | good, covered by duration_nested. Reserve |
| one_of_nested | 8/10 | 10/10 | good, covered by one_of_first_impossible. Reserve |
| speed_reach_target | 3/10 | 10/10 | Frenetix cannot track an absolute speed |
| speed_rampup_then_hold | 1/10 | 10/10 | same |
| speed_rampup_then_hold_timed | 0/10 | 2/10 | plan ramps in one step, no car can |
| keep_speed_modifier | 1/10 | 2/10 | same |

**Gap.** No example with an absolute speed value works in Frenetix. The only speed example is the
relative one (5). The reason is in the planner (speed changes of 8 m/s per second, cars manage about 4)
and in Frenetix, see [BENCHMARK_FRAMING.md](BENCHMARK_FRAMING.md). If the paper needs an absolute
speed, `speed_reach_target` is the best candidate (BeamNG 10/10).
