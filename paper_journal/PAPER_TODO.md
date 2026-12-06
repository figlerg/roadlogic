# Notes for the journal paper

What is still open before writing, and what to say. [CHANGES.md](benchmark/CHANGES.md) has every change
since HSCC with its effect.

## 1. Collisions: keep the verdicts, warn and show them (done 2026-12-06)

The monitor ignores collisions, so a run in which cars overlap can be positive. We keep it that way, but
make it visible. Every simulated run, Frenetix included, is checked when its summary is written
(`monitoring/collisions.py`, car outlines 4.9 x 1.9 m overlapping at a 0.1 s step). Positive runs with a
collision print a warning, are listed in `summary_log.json` and get a red cross hatch in the figures.
All summaries were re-aggregated, no verdict changed. Counts per experiment are in the paper tables
(`plots/tables/paper_tables.md`, "Frenetix collisions" and "BeamNG collisions").

- [ ] TODO Felix: one sentence in the paper: "the monitor checks the specification, not safety. Runs in
  which cars overlap are marked in the figures"

## 2. Spec fixes (done 2026-12-04, state them upfront in the paper)

- **exp_001**: ego's last phase gets `duration: [2s..5s]` (`specs_paper/exp_001.osc`, exp_001_b uses it too
  via `SPEC_FIXES` in run_benchmark.py). Without it the plan may change lane back within 1 s at 12 m/s, which
  no simulated car can drive. Frenetix 0/10 to 8/10, exp_001_b 21/50 to 45/50, BeamNG 10/10.
  HSCC's 10/10 was a monitor bug: the old monitor scored "ego left of car1" as met while both were in one
  lane and accepted every run at t = 0.2 s. Ego never changed lane.
- **Speed examples** (new, ours): they now start from rest (`speed(0mps, at: start)`), and the ramps have a
  duration. Before, a speed keep gave the car a free start speed and the plan started at speed while every
  simulated car starts from rest. keep_speed_modifier started at 5 m/s, impossible in any simulator.
  Results (Frenetix / BeamNG): reach_target 3/10 / 10/10, rampup 1/10 / 10/10, rampup timed 0/10 / 2/10,
  keep_speed_modifier 1/10 / 2/10. Frenetix tracks speed targets poorly, and plans accelerate faster than
  simulated cars (see 3).

- [ ] TODO Felix: one paragraph naming both fixes and the HSCC monitor bug
- [ ] TODO Felix: frame the speed examples as encoding and monitor examples whose simulation outcome
  depends on the simulator's speed tracking (BeamNG passes ramp and target)

## 2b. exp_004_b: 0/7 instead of HSCC's 4/12

The 100 s planning limit per instance. Planning is slower now (same cause as section 4), so fewer and
other instances finish: none of HSCC's 4 positive instances finished in time. Planned with a long limit,
those 4 give 3/4 positive with the current code. The instances that do finish in 100 s have plans where ego
changes lane through car1 between two whole seconds (6 of 7 collide in Frenetix).

Confirmed 2026-12-06 (`overnight_exp004b.sh`, `benchmark/out_exp004b_600s/`): with 600 s per instance all 50
instances plan (7975 s in total), 27/50 positive with the defaults (1 deviated), 24/50 with the paper's
settings. HSCC: 12 planned, 4 positive. The final benchmark with 100 s: 8 planned, 1 positive.

- [ ] TODO Felix: report the 100 s numbers (as in HSCC) and the 600 s run next to them

## 3. Threats to validity

- Plans may change speed by 8 m/s per second (`max_velocity_change_lon`), simulated cars manage about 4.
  Limiting plans to 4 helps most experiments but breaks exp_002 (10/10 to 0/10, collisions), so it stays
  off.
- Every simulated car starts from rest, a plan may start at any speed. Starting at the plan's speed
  helps only a little.
- The planner keeps cars apart only at whole seconds, so a lane change can cut through a neighbour
  between two steps. And nothing makes the last state of a plan safe to continue from
  (`speed_relative`).
- The planner's constants were tuned with Frenetix. BeamNG and CARLA prefer other values on some
  experiments.

- [ ] TODO Felix: write these up

## 4. Variability planning got slower: cause found, fix postponed

exp_007_b: 92 s in the paper, 1031 s now. The 39 instances with a plan are as fast as before (under 1 s
each). The 11 without a plan take 88 s each instead of 3.5 s: 974 of the 1031 s.

Cause: change 2 in CHANGES.md, "plans end at the last goal". It added the rule
`:- query(t), goal(_,t-1).` (no plan may already be complete one step earlier). Proving that no plan
exists with this rule is slow. On one instance without a plan:

| plans end at the last goal | durations | time |
|---|---|---|
| yes (now) | yes (now) | 45 s |
| no (HSCC padding) | yes | 3.8 s |
| no | no (HSCC) | 4.7 s |

A fix exists but stays off main for this paper: branch `feature/plan-found` (4581374). Rule C is
switched on only after the first plan length with a plan. exp_007_b planning goes from 1031 s to 126 s,
with the same outcomes, plan counts and lengths everywhere and the suites green. But it changes the
solver's enumeration order, so the sampled plans differ from every earlier run (every commit since
40d9d9d gives identical plans, only this fix changes them). The verdicts move a lot with the sample:
Frenetix 155 to 134 of 210 positive, BeamNG 155 to 165, and the overtake (exp_004,
keep_scenario_scope) drops to 0/10 and 2/10 in Frenetix. So the paper keeps the HEAD plans and the
slow timing. Merge the branch after the paper.

- [ ] TODO Felix: one sentence on the timing: plans end at their last goal, and proving that no such plan
  exists takes longer (exp_007_b, exp_005_b)
- [ ] TODO Felix: threat to validity: with 10 sampled plans the success rates depend noticeably on which
  plans are drawn (the numbers above)

## 4b. Code review (2026-12-06)

`CODE_REVIEW.md` lists the logic that changed since HSCC, by priority, and nine suspicious findings.
S1 (`<` in the monitor accepts equal values) changes no verdict in any saved run
(`benchmark/strict_check.py`). S2 (`!=` crashes the monitor) and S3 (a keep in a composition's `with:`
block is dropped silently) do not affect any current spec but should be fixed or rejected with an error.

- [ ] TODO Felix: go through priority 1 of CODE_REVIEW.md, decide on S1 to S3

## 5. After 1 to 4

- [ ] push `feature/beamng`, merge into main, create `artifact-tcps`
- [ ] after the paper: merge `feature/plan-found` (faster no-plan proofs, new plan samples)

## Not for this paper (future work)

Collisions from the simulators' own sensors, a safety condition on the plan's last state, planner
constants per simulator, CARLA local mode tested on Linux.
