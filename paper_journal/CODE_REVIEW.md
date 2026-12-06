# Code review list: core logic changed since the HSCC artifact

This list covers the core tool only: parsing, the ASP encoding, the monitor, the mapping of plans to
CommonRoad and the end of the simulation. Plotting and experiment scripts are left out.

- Base: `2c73b39` (merge-base with `artifact-hscc26`). Head: `feature/beamng` at `66423f9`.
- Diff of one file: `git diff 2c73b39 HEAD -- <file>`. Commits on one file: `git log --oneline 2c73b39..HEAD -- <file>`.
- Line numbers are for HEAD. Link paths are relative to the repo root. The working tree currently has uncommitted edits in
  `monitoring/aggregate_monitoring_results.py` and `commonroad_extensions/beamng/execute.py`, and an
  untracked `monitoring/collisions.py`. They are not reviewed here.
- What each change did to the benchmark is in [CHANGES.md](paper_journal/benchmark/CHANGES.md).
- Tests are scripts, not pytest. "Test" below names the script and the spec in its case list.

## Priority 1: logic that changes verdicts or plans

### Planner: the ASP instance ([planning/Planner.py](planning/Planner.py))

**P1.1 Goal rule and end of plan.** [Planner.py:657-690](planning/Planner.py#L657-L690)
- Builds `goal(T1..Tn,t)` from the per-edge goals, then forbids `goal(...,t-1)` so a plan ends at the
  first step where all goals can be met (`PAD_AFTER_GOALS=False`). Keep and duration literals are appended to the goal rule.
- Check: the plan length is now the earliest completion. Is that what the paper says?
  `goal(...,t-1)` is derived without `query`, so is it always available at horizon t? With
  `extra_horizon` collecting plans at h+1 and h+2, every later plan must still be minimal for its own split.
- Commits: 1e12b90, 2401630, 068b972, 2f99b73 (no empty-body goal rules).
- Test: `run_duration_tests.py` (`last_goal_between` in `duration_min`, `duration_exact`).

**P1.2 Per-edge goal rules.** [Planner.py:589-655](planning/Planner.py#L589-L655)
- One `goalN(t)` per edge after the first. Actors with a speed constraint on that edge get a velocity
  variable `V<j>` in the `dyn` term, everyone else keeps `_`.
- Check: an edge with no constraints now gives `goalN(t) :- time(t).` Is a phase with no end
  constraint meant to be free? Is the `done_atoms` dedup safe when two constraints render to the same string?
- Commits: 2f99b73, 6774c89, e9dae0b.
- Test: `run_speed_tests.py` (`speed_start_end`, `speed_relative`).

**P1.3 Keeps inside an invocation (phase windows).** [Planner.py:343-396](planning/Planner.py#L343-L396), step rule [Planner.py:687-690](planning/Planner.py#L687-L690)
- A keep scoped to an invocation becomes `keep_broken(i,t)`, `keep_held(i,From,To)` built forward in
  `#program step(t)`, and the literal `keep_held(i,start,end)` in the goal rule. Windows are half open
  `[T(k-1), Tk - 1]`, only the last phase is closed. A zero-length phase gives the empty window `keep_held(i,t,t-1)`.
- Check: `step(t)` uses `not keep_broken(I,t)`, which is defined in `check(t)`. This is only sound because
  both are grounded in one `ctl.ground` call ([generate_plans.py:95-104](planning/asp/generate_plans.py#L95-L104)).
  Is the half-open window what the paper's semantics says for "holds during the invocation"? For a
  stability keep, `keep_held(i,t,t)` holds unconditionally, so the change into the first step of the window is not checked (compare P1.15).
- Commits: 603976a, 7b8247a (no shared boundary step), 984a413 (skip keeps on an alternative not taken).
- Test: `run_keep_tests.py` (`keep_phase_scope`, `keep_adjacent_phases`, `keep_lane_change_from_rest`, `keep_lane_modifier`, `keep_speed_modifier`).

**P1.4 Scenario-wide keeps.** [Planner.py:692-698](planning/Planner.py#L692-L698), [Constraint.py:889-935](planning/intermediate_structure/Constraint.py#L889-L935)
- Each becomes an integrity constraint in `check(t)` from the negated relation (`FORBIDDEN`, [Constraint.py:856](planning/intermediate_structure/Constraint.py#L856)).
- Check: the negation table, the sign of the offset for relative constraints (`X1 op X2 + c`), and that
  `t=0` is covered (it is, `check(0)` sees the init state). An unsat program is the inconsistency claim of the paper. Is UNSAT reported as such and not as a timeout?
- Commits: deaef02, ac24813, e09818c.
- Test: `run_keep_tests.py` (`keep_scenario_scope`, `keep_inconsistent_direct`, `_speed`, `_parallel`, `_nonlocal`).

**P1.5 Durations.** [Planner.py:307-341](planning/Planner.py#L307-L341), use at [Planner.py:671-675](planning/Planner.py#L671-L675), horizon cap [Planner.py:238-241](planning/Planner.py#L238-L241)
- A duration over phases k1..k2 becomes `low <= T(k2) - T(k1-1) <= high`, with `T0 = 0`. One step is one second.
  A duration over the whole plan also caps `imax`.
- Check: closed window here, half open for keeps. Is that consistent with the monitor (P1.13)? The cap
  uses `self._horizon_cap`, which is instance state written by `create_asp_instance` per path. It is read
  right after, so it works today. Would it break if instance creation and solving were ever split?
- Commits: 04ffd42, 984a413.
- Test: `run_duration_tests.py` (all 11 cases, including the unsat ones).

**P1.6 Initial state and initial speed choice.** [Planner.py:404-586](planning/Planner.py#L404-L586)
- Actors with a speed constraint at the start, or any speed keep, get a free initial velocity
  `dyn(V,0)`, all others start with `dyn(1,0)`. Legacy mode anchors `ego` at lane 2 when no actor has an
  absolute placement. `obstacle` is taken from the spec when it has absolute lane and position.
- Check: constraints on the first edge are only emitted when they are used to ground an actor
  (one pair per actor, then `break` at line 577). There is no goal rule for edge 0 (line 592). So a
  first-edge constraint between two actors that are grounded through other partners never reaches ASP.
  Is that acceptable? A speed-constrained actor may start at speed 0, others never can. Is that intended?
  `has_absolute` now ignores speed (line 412). Does legacy mode still trigger for specs without `ego`?
- Commits: 6774c89, e9dae0b, ac24813, 97e810c, 55fe151.
- Test: `run_speed_tests.py` (`speed_start_end`, `speed_constant`), `run_keep_tests.py` self test.

**P1.7 Every path planned.** [Planner.py:139-268](planning/Planner.py#L139-L268), [generate_plans.py:25-115](planning/asp/generate_plans.py#L25-L115)
- One instance and one clingo generator per path through the translation graph (one per `one_of`
  alternative and per order of parallel ends). Plans are interleaved, duplicates count once.
  `extra_horizon` stops a path two horizons after its first plan.
- Check: the dedup key is `str(sorted(model.holds))`. The `share` logic in live mode. `TimeoutError` on one
  path drops only that path. No plan on any path raises `NoModelException`. Is "UNSAT on every path"
  the right definition of inconsistent for a `one_of`?
- Commits: 40d9d9d, 01adb19 (`ROADLOGIC_CLASP_ARGS`).
- Test: `run_path_tests.py` (all six functions).

### Parsing into constraints ([planning/parse/TranslationGraphVisitor.py](planning/parse/TranslationGraphVisitor.py))

**P1.8 keep bodies.** [TranslationGraphVisitor.py:247-487](planning/parse/TranslationGraphVisitor.py#L247-L487)
- Parses `keep(a.lane|speed <op> value)`, `in [..]` ranges (two invariants), `keep(a.f == param)` as a
  stability keep, and `keep(a.space_gap(b, longitudinal) ...)` as a relational position keep. `default` is rejected.
- Check: `!=` is accepted here but cannot be monitored (see S2). Sign convention of `space_gap`
  (receiver ahead is positive). Units are only checked by `visitPhysical_literal`, so is a keep against a
  bare integer accepted?
- Commits: deaef02, e09818c, e3ea58b.
- Test: `run_keep_tests.py` (`keep_speed_range`, `keep_speed_comparison`, `keep_relational_distance`, `keep_hard_qualifier`).

**P1.9 Modifiers as sugar, and the `at` default.** [TranslationGraphVisitor.py:510-576](planning/parse/TranslationGraphVisitor.py#L510-L576)
- A modifier without `at` (or with `at: all`) is now an invariant over the invocation. `keep_lane()` and
  `keep_speed()` become stability keeps.
- Check: this changes the meaning of any old spec that omitted `at`. Do all paper specs give `at`? A
  modifier in a composition's `with:` block is lost (S3). A modifier written as a scenario member is dropped (S8).
- Commits: e09818c, 8c54ae4, 847b9f2.
- Test: `run_keep_tests.py` (`keep_lane_modifier`, `keep_speed_modifier`, `keep_relational_modifier`, `keep_lane_args`).

**P1.10 Scope of keeps and durations.** [TranslationGraphVisitor.py:152-211](planning/parse/TranslationGraphVisitor.py#L152-L211), [TranslationGraphVisitor.py:582-622](planning/parse/TranslationGraphVisitor.py#L582-L622), scenario members [TranslationGraphVisitor.py:44-75](planning/parse/TranslationGraphVisitor.py#L44-L75)
- An invocation's keeps get `scope = behavior_node`. A composition's duration covers every label in its
  subgraph. Scenario-member keeps keep `scope = None`.
- Check: `visitComposition` never visits the composition's `behavior_with_declaration` (S3).
- Commits: deaef02, 04ffd42.
- Test: `run_duration_tests.py` (`duration_nested_deep`, `duration_invocation`).

**P1.11 Units and durations.** [TranslationGraphVisitor.py:656-744](planning/parse/TranslationGraphVisitor.py#L656-L744)
- Only `m`, `s`, `mps`, whole numbers. Durations must be in `s`. Other composition arguments are rejected.
- Check: no conversion at all, so 1 m = 1 segment and 1 s = 1 step is baked in. CLAUDE.md shows
  `kph` examples, the parser rejects `kph`. `create_plan_scenarios.py --step-length` is the diversity
  step, not a time step, so nothing can change this silently.
- Commits: aba90f2, 04ffd42.
- Test: `run_duration_tests.py` (`duration_wrong_unit`, `duration_overlap`).

**P1.12 Speed and parallel composition in the IR.** [Constraint.py:300-433](planning/intermediate_structure/Constraint.py#L300-L433), [Constraint.py:610-675](planning/intermediate_structure/Constraint.py#L610-L675), [TranslationGraph.py:120-198](planning/intermediate_structure/TranslationGraph.py#L120-L198)
- `Modifier.SPEED` renders to `V<i>`. Parallel composition now allows one side to move only when the other
  side stays in place (stuttering fix). Invariants and durations are carried through `*`, `+`, `%`.
- Check: the stuttering fix changes the automaton for every parallel spec, so also the paper's. Is the
  new product exactly "either side or both"? `Relation.__hash__` is new (18af3d3).
- Commits: e0a7a27, 6774c89, e9dae0b, 18af3d3.
- Test: only indirectly, through parallel specs (`keep_phase_scope`, `duration_nested`).

### Monitor ([monitoring/Monitor.py](monitoring/Monitor.py))

**P1.13 Ring, strictness and equality tolerance.** [Monitor.py:33-95](monitoring/Monitor.py#L33-L95), [Monitor.py:883-979](monitoring/Monitor.py#L883-L979)
- Default ring is now `TolerantBooleanMonitor` (was MinMax, which ignored its argument). Every comparison
  has slack `1e-3`. `==` on position or speed uses `|a-b| <= 0.5`.
- Check: the slack makes `<` and `>` non-strict, also on lanes (S1). Is 0.5 m for `position(20m)` the intended reading?
- Commits: 915b51f, 6023305.
- Test: none checks strictness. `run_monitor_tests.py` perturbs values far beyond the tolerance.

**P1.14 Keeps as guards, shortcuts, initial location.** [Monitor.py:100-152](monitoring/Monitor.py#L100-L152), [Monitor.py:211-260](monitoring/Monitor.py#L211-L260), [Monitor.py:561-675](monitoring/Monitor.py#L561-L675), [Monitor.py:1016-1036](monitoring/Monitor.py#L1016-L1036)
- A keep is a guard on transitions into its locations and on their self loops, plus the edge into the
  final location. Shortcut transitions let one sample meet up to 3 phase goals. The initial location
  lost its self loop, so the first sample must already satisfy the first edge.
- Check: scenario keeps also guard the final location's self loop, so they are checked while cars cruise
  after the plan (S5). Removing the initial self loop changes HSCC verdicts. `MAX_SKIPPED_PHASES=2` vs
  the planner, which allows any number of goals at one step.
- Commits: 915b51f, badbad5.
- Test: `run_monitor_tests.py` (`keep_scenario_scope`, `keep_adjacent_phases`, `keep_lane_modifier`, `keep_relational_distance`).

**P1.15 Stability keeps in the monitor.** [Monitor.py:97-127](monitoring/Monitor.py#L97-L127), [Monitor.py:861-880](monitoring/Monitor.py#L861-L880)
- `keep_lane()` and `keep_speed()` compare each sample with the previous one. Speed may drift 0.5 per sample.
- Check: drift is per 0.1 s sample, so unbounded over a phase (S6). The entering sample is compared with a
  sample from the previous phase, which the planner does not check (P1.3).
- Commit: 915b51f.
- Test: `run_monitor_tests.py` (`keep_lane_modifier`). `keep_speed_modifier` is only checked as positive.

**P1.16 Durations and clocks.** [Monitor.py:155-209](monitoring/Monitor.py#L155-L209), [Monitor.py:263-327](monitoring/Monitor.py#L263-L327), [Monitor.py:531-541](monitoring/Monitor.py#L531-L541)
- A duration starting with the scenario is a guard on `current_t` (seconds) when the region is left.
  Others get a clock per run in `TimedBooleanMonitor`, which tracks (location, clock starts) pairs.
- Check: planner steps are seconds, trace times are seconds from `LANE.csv`, so units match. A region
  crossed by a shortcut counts as length 0. Only the boolean ring supports clocks.
- Commits: aa28c57, 6023305.
- Test: `run_monitor_tests.py` (`keep.osc` with `scale_time`, `duration_invocation` twice).

**P1.17 Trace reading and verdict output.** [Monitor.py:698-837](monitoring/Monitor.py#L698-L837), [Monitor.py:997-1013](monitoring/Monitor.py#L997-L1013), summary at HEAD `aggregate_monitoring_results.py:55-88`
- Reads lanes, positions and now `CURRV.csv` speeds. Cuts the trace at the first sample where the
  variable set changes. Locations are written in a fixed order, the summary picks the `final=True` column.
- Check: if `CURRV.csv` lacks a time that `LANE.csv` has, the variable set changes and the trace is cut there.
  A `KeyError` during evaluation writes no CSV, which the summary reports as "no monitoring results".
- Commits: 483b6d6, 647ebc1, 6023305.
- Test: none.

### Execution ([commonroad_extensions/](commonroad_extensions))

**P1.18 Goal windows in map_plan.** [map_plan.py:74-113](commonroad_extensions/plan_execution/map_plan.py#L74-L113), [map_plan.py:270-329](commonroad_extensions/plan_execution/map_plan.py#L270-L329)
- Every plan step is a waypoint with a time window `[t, t+1]` s. Cars whose speed the spec constrains
  get a speed window (lowest to highest planned speed before the waypoint, plus or minus 0.5). Each car
  gets a hidden last goal with only a time. Initial speed is 0 unless `ROADLOGIC_INITIAL_SPEED=plan`.
- Check: since every step is a waypoint, "range" is the single speed at t-1. `speed_actors` is matched
  by name (`str(agent_id)`). Is `speed_constrained_actors` complete (it reads edges and invariants)?
- Commits: 2a1dd9c, 5a604c6, c52a674, 46dee8c, 647ebc1, f930425, f5f516c, 5eab4a9.
- Test: none directly. `run_experiment_tests.py full` runs the pipeline.

**P1.19 End of simulation and skipped waypoints.** [macro_agent_simulation.py:205-212](commonroad_extensions/scenario_execution/macro_agent_simulation.py#L205-L212), [macro_agent_simulation.py:302-367](commonroad_extensions/scenario_execution/macro_agent_simulation.py#L302-L367), [macro_agent_simulation.py:796-807](commonroad_extensions/scenario_execution/macro_agent_simulation.py#L796-L807)
- A car that passes a waypoint without meeting it skips to the next and logs it. The simulation ends
  when every car is cruising on its hidden goal or done, at most `FINAL_CAP` s after the plan.
- Check: on the hidden goal `last_goal_position` is the end of the reference path, so `_passed_goal`
  ends a car only at the end of the road. A static obstacle always counts as cruising. A car that
  collides is "done", and the monitor then cuts the trace for all cars.
- Commits: 647ebc1, f930425.
- Test: none.

**P1.20 Velocity patch.** [velocity_patch.py:39-105](commonroad_extensions/scenario_execution/velocity_patch.py#L39-L105)
- Replaces Frenetix's `calculate_desired_velocity`: aim at distance over time to the current goal, clamp
  into the goal's speed window. Without a window it falls back to the original.
- Check: `current_goal_state` picks a goal by time, not by `current_goal_index`. This is fine only if
  `self.planning_problem` holds just the current sub goal (`_setup_planning_problem` builds a one-state
  `GoalRegion` at line 142). Confirm that the velocity planner sees that local problem.
- Commits: 72aaadf, 5a604c6, 218a86e, c52a674.
- Test: none. `tests/check_speed_fluctuation.py` is a diagnostic.

## Priority 2: switches and defaults

| name | default | read at | effect |
|---|---|---|---|
| `PAD_AFTER_GOALS` | `False` | [Planner.py:31](planning/Planner.py#L31) | True adds `t > Tn + 1` (HSCC) |
| `HONOUR_DURATION` | `True` | [Planner.py:36](planning/Planner.py#L36) | False ignores durations (HSCC) |
| `ROADLOGIC_PATH_MODE` | `live` | [Planner.py:47](planning/Planner.py#L47) | `first` is HSCC |
| `ROADLOGIC_MAX_OPEN` | `8` | [Planner.py:48](planning/Planner.py#L48) | open solvers in live mode |
| `ROADLOGIC_EXTRA_HORIZON` | `2` | [Planner.py:53](planning/Planner.py#L53) | `-1` searches to `imax` (HSCC) |
| `MANY_PATHS` | `20` | [Planner.py:55](planning/Planner.py#L55) | warning only |
| `ROADLOGIC_CLASP_ARGS` | empty | [generate_plans.py:37](planning/asp/generate_plans.py#L37) | extra clingo options, e.g. `-c max_velocity_change_lon=4` |
| `COMPARISON_EPSILON` | `1e-3` | [Monitor.py:38](monitoring/Monitor.py#L38) | slack on every comparison |
| `ROADLOGIC_EQUALITY_TOLERANCE` | `0.5` | [Monitor.py:46](monitoring/Monitor.py#L46) | `==` on position and speed |
| `STABILITY_TOLERANCE` | `0.5` | [Monitor.py:97](monitoring/Monitor.py#L97) | per-sample drift for `keep_speed()` |
| `ROADLOGIC_TIMED_MONITOR` | `1` | [Monitor.py:168](monitoring/Monitor.py#L168) | `0` refuses later-phase durations |
| `MAX_SKIPPED_PHASES` | `2` | [Monitor.py:211](monitoring/Monitor.py#L211) | phases one sample may cross |
| `ROADLOGIC_GOAL_VELOCITY` | `1` | [map_plan.py:78](commonroad_extensions/plan_execution/map_plan.py#L78) | `0` gives no speed windows (HSCC) |
| `ROADLOGIC_GOAL_VELOCITY_TOLERANCE` | `0.5` | [map_plan.py:81](commonroad_extensions/plan_execution/map_plan.py#L81) | window width |
| `ROADLOGIC_GOAL_VELOCITY_SOURCE` | `range` | [map_plan.py:89](commonroad_extensions/plan_execution/map_plan.py#L89) | `segment`, `departure` |
| `ROADLOGIC_GOAL_VELOCITY_SCOPE` | `constrained` | [map_plan.py:96](commonroad_extensions/plan_execution/map_plan.py#L96) | `all` |
| `ROADLOGIC_FINAL_SLACK` | `end` | [map_plan.py:107](commonroad_extensions/plan_execution/map_plan.py#L107) and [macro_agent_simulation.py:93](commonroad_extensions/scenario_execution/macro_agent_simulation.py#L93) | `0` is HSCC, `<n>` fixed seconds |
| `ROADLOGIC_FINAL_CAP` | `10` | [map_plan.py:108](commonroad_extensions/plan_execution/map_plan.py#L108) | upper bound for `end` |
| `ROADLOGIC_INITIAL_SPEED` | `0` | [map_plan.py:113](commonroad_extensions/plan_execution/map_plan.py#L113) | `plan` starts at the plan's speed |
| `ROADLOGIC_VELOCITY_PATCH` | `1` | [velocity_patch.py:29](commonroad_extensions/scenario_execution/velocity_patch.py#L29) | `0` is stock Frenetix |
| `ROADLOGIC_VELOCITY_PATCH_MODE` | `clamp` | [velocity_patch.py:34](commonroad_extensions/scenario_execution/velocity_patch.py#L34) | `average` ignores the window |

Hard-coded assumptions worth a look: `time_unit = 10` (plan step 1 s, simulation step 0.1 s) at
[map_plan.py:278](commonroad_extensions/plan_execution/map_plan.py#L278), `placement=2` for legacy
`ego` at [Planner.py:450](planning/Planner.py#L450), syma variable domains `(-100, 100)` in
`populate_syma_aut`, `max_velocity_change_lon = 8` and `max_velocity_lon = 12` in
`planning/asp/encoding/constants.lp` (see the "Open" section of CHANGES.md). All env switches are read
once at import, and `Monitor.from_osc2_file` is `lru_cache`d per path.

## Priority 3: backends and glue

- `create_scenarios/create_plan_scenarios.py:79-91` and `variability_experiments.py:56-60`: `speed_constrained_actors` feeds P1.18. Short, check it reads relative speed constraints correctly.
- `monitoring/plan_deviation.py`: reads `missed_waypoints.csv` from `simulation_*` folders. Feeds the "deviated" count only, not verdicts.
- `monitoring/gen_monitoring_results.py`: now passes `TolerantBooleanMonitor`. One line, but it is what selects the ring for every benchmark.
- `stitched_execution.py:534-537`: installs the velocity patch at import.
- BeamNG (`commonroad_extensions/beamng/`, about 700 lines): `map_plan_beamng` and `_continue_all` in [map_plan.py:1003-1123](commonroad_extensions/plan_execution/map_plan.py#L1003-L1123) turn a plan into timed scripts and continue cars along their lane. `execute.py` records a trace and writes an executed scenario. Check that the recorded trace feeds the same monitor with the same time base.
- CARLA (`commonroad_extensions/carla/`, about 400 lines): same idea, driven through a separate Python. Lowest priority.

## Suspicious or inconsistent (verified)

- **S1. `<` and `>` are not strict in the monitor.** `TolerantBooleanEvaluator.d_less` accepts
  `val1 < val2 + 1e-3`, so equal lanes satisfy `l(ego) < l(car1)`. Verified by evaluating
  `convert_relative_constraint(RelativeConstraint("ego","car1",LANE,L))` with both lanes 1: not violated.
  The docstring says lanes are unaffected and CHANGES.md section 1 says strict. Affects every
  `left_of`, `right_of`, `faster_than`, `slower_than` and `keep(... < ...)`. [Monitor.py:70-77](monitoring/Monitor.py#L70-L77)
  Impact measured 2026-12-06 with `paper_journal/benchmark/strict_check.py` (re-monitors the saved Frenetix
  traces with strict `<` and `>`, writes nothing to out/): 0 of 412 verdicts change, on every benchmark
  experiment and every new example. The strict check runs (about 3000 comparisons per experiment), but the
  other goals of the same phase (positions) already rule out the equal-lane case. Proposed fix, not applied:
  `d_less` returns `not val1 < val2`, `d_greater` returns `not val1 > val2`, plus a monitor test with equal lanes.
- **S2. `!=` crashes the monitor.** The parser and the planner accept `keep(car1.lane != 2)`, the monitor
  builds a `NotNode`, and syma-arv's evaluator raises "Cannot evaluate the Not node". Verified by
  evaluating a `NotNode(EqualNode(...))` with `TolerantBooleanEvaluator`. No test uses `!=`.
- **S3. A keep in a composition's `with:` block is silently dropped.** `visitComposition` never visits
  `behavior_with_declaration`, which the grammar allows (`openscenario2.g4:187`). Verified by parsing a
  `serial` with `with: keep(car1.lane == 3)`: the graph has no invariants and no error is raised.
- **S4. First-edge constraints can be lost.** Init rules only contain the constraints of the one pair used
  to ground each actor, and edge 0 gets no goal rule. Verified by reading [Planner.py:531-593](planning/Planner.py#L531-L593).
  The grounding loop predates HSCC, but specs now have more actors and speed constraints at the start.
- **S5. Scenario keeps are checked after the plan ends.** `covered_locations` returns every node for
  `scope=None`, including the final one, and `add_self_loops` puts the keep on the final self loop. So a
  scenario keep also applies to the up to 10 s of cruising that the planner never planned. Verified by reading [Monitor.py:141-152](monitoring/Monitor.py#L141-L152) and [Monitor.py:1016-1036](monitoring/Monitor.py#L1016-L1036).
- **S6. `keep_speed()` allows unbounded drift in the monitor.** The guard compares consecutive 0.1 s samples
  with tolerance 0.5, so a car may change speed by up to 5 mps per second for the whole phase. The planner
  forbids any change. Verified by reading `convert_invariant` and `with_previous`.
- **S7. `FINAL_SLACK` is read in two modules.** `map_plan.py` reads it when scenarios are generated,
  `macro_agent_simulation.py` when they are executed. Different values in the two steps give a hidden goal
  without the skip logic or the reverse. Verified by grep. `int(FINAL_SLACK)` also fails on a non-integer value.
- **S8. A modifier written as a scenario member is dropped.** With `at: start` it returns a tuple, and the
  member loop in `visitScenario_declaration` only keeps `Actor`, `SamplingHint` and `Invariant`. A
  scenario-level `keep_lane()` would keep the actor `"self"`, since only invocations substitute it. Verified by reading [TranslationGraphVisitor.py:52-63](planning/parse/TranslationGraphVisitor.py#L52-L63), not run.
- **S9. Stale comments.** The `Invariant` docstring says invocation scope is "recorded but not acted on"
  ([Constraint.py:815-819](planning/intermediate_structure/Constraint.py#L815-L819)). `run_monitor_tests.py` says speed equality is exact, but `EQUALITY_TOLERANCE` is 0.5.
  ARCHITECTURE.md and docs/method.md still name MinMax as the default ring.
