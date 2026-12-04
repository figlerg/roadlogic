# Notes for the journal paper

What is still open before writing, and what to say. [CHANGES.md](benchmark/CHANGES.md) has every change
since HSCC with its effect.

## 1. Collisions: keep the verdicts, warn and show them

The monitor ignores collisions, so a run in which cars overlap can be positive. We keep it that way, but
make it visible.

State now: only the BeamNG and CARLA runs are checked (car outlines 4.9 x 1.9 m overlapping at a 0.1 s
step, `beamng/execute.py:collisions`). They are counted on the console, not in any plot. The Frenetix
runs, which the paper's figures use, are not checked at all.

Proposal (needs your ok, touches 3 files):
- run the same check on every simulated trace, Frenetix included, when the summary is written
  (`monitoring/aggregate_monitoring_results.py`), and list the runs with a collision in `summary_log.json`
- print a warning per run with a collision
- draw them in `vis_success_rates.py` like the deviated runs: a positive run with a collision gets its own
  hatch

- [ ] TODO Felix: ok the proposal
- [ ] TODO Felix: one sentence in the paper: "the monitor checks the specification, not safety. Runs in
  which cars overlap are marked in the figures"

## 2. exp_001: the spec fix

Proposed fix, already tested (`benchmark/specs_variants/exp_001_duration.osc`): ego's last phase gets a
duration.

```
c1_1: ego.drive(duration: [2s..5s]) with:
```

Why, in one sentence for the paper: *the original specification admits a plan in which ego changes lanes
within 1 s at 12 m/s, which no simulated car can drive, so we give ego's last phase a duration of 2 to
5 s.*

Background: in the HSCC paper exp_001 was 10/10 positive only because of a monitor bug. The old monitor
scored "ego left of car1" as met while both cars were still in one lane, so it accepted every run at
t = 0.2 s, before anything happened. In fact ego never changed lane (Frenetix found no feasible
trajectory). With the strict monitor exp_001 is 0/10, with the duration 8/10, and ego changes lane in 10
of 10.

- [ ] TODO Felix: decide whether `specs_paper/exp_001.osc` gets the duration (then rerun exp_001 and
  exp_001_b)
- [ ] TODO Felix: mention the HSCC monitor bug in the paper (a correction of the HSCC numbers)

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

## 5. After 1 to 4

- [ ] push `feature/beamng`, merge into main, create `artifact-tcps`
- [ ] after the paper: merge `feature/plan-found` (faster no-plan proofs, new plan samples)

## Not for this paper (future work)

Collisions from the simulators' own sensors, a safety condition on the plan's last state, planner
constants per simulator, CARLA local mode tested on Linux.
