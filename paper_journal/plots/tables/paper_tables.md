# Result tables (benchmark out/, BeamNG 2026-12-07_plain and 2026-12-07_variability_all)

Frenetix columns use the defaults (sim_default). "d" counts positive runs that skipped a waypoint of the plan.
Collisions count runs of any verdict in which two car outlines overlap (monitoring/collisions.py).
BeamNG runs the same plans, all of them (Frenetix on the same plans in brackets for the variability experiments).


## HSCC benchmark, rerun

| exp | scenario | planned/no plan/timeout | plan s HSCC | plan s now | positive HSCC | positive Frenetix | Frenetix collisions | positive BeamNG | BeamNG collisions |
|---|---|---|---|---|---|---|---|---|---|
| 001-b | Follow | 10/0/0 | 24 | 25 | 10/10 | 8/10 | 0 | 10/10 | 0 |
| 002-b | Overtake | 10/0/0 | 39 | 25 | 10/10 | 10/10 | 3 | 9/10 | 10 |
| 003-b | Overtake + 3rd actor | 10/0/0 | 54 | 36 | 10/10 | 10/10 | 10 | 1/10 | 10 |
| 004-b | Overtake + fixed lane | 10/0/0 | 2731 | 319 | 10/10 | 9/10 (9 d) | 5 | 1/10 | 1 |
| 005-b | Overtake + obstacle | 10/0/0 | 95 | 42 | 10/10 | 10/10 | 0 | 0/10 | 10 |
| 006-b | Change lane | 10/0/0 | 25 | 26 | 10/10 | 10/10 | 0 | 10/10 | 0 |
| 007-b | Dodge obstacle | 10/0/0 | 19 | 29 | 10/10 | 7/10 | 8 | 10/10 | 1 |
| 001-r | Follow (var.) | 50/0/0 | 377 | 145 | 50/50 | 45/50 (16 d) | 10 | 37/50 [45/50] | 3 |
| 002-r | Overtake (var.) | 50/0/0 | 830 | 1083 | 35/50 | 37/50 (6 d) | 27 | 37/50 [37/50] | 42 |
| 003-r | Overtake + 3rd actor (var.) | 50/0/0 | 1954 | 1927 | 39/50 | 36/50 (27 d) | 24 | 28/50 [36/50] | 47 |
| 004-r | Overtake + fixed lane (var.) | 8/0/42 | 12140 | 12685 | 4/12 | 1/8 | 6 | 4/8 [1/8] | 4 |
| 005-r | Overtake + obstacle (var.) | 44/6/0 | 1390 | 673 | 24/36 | 23/44 (6 d) | 36 | 43/44 [23/44] | 41 |
| 006-r | Change lane (var.) | 50/0/0 | 78 | 73 | 50/50 | 50/50 | 0 | 50/50 [50/50] | 1 |
| 007-r | Dodge obstacle (var.) | 39/11/0 | 92 | 1102 | 26/39 | 26/39 | 34 | 39/39 [26/39] | 24 |

## New examples, 10 plans each

| example | what it shows | plan s | positive Frenetix | Frenetix collisions | positive BeamNG | BeamNG collisions |
|---|---|---|---|---|---|---|
| keep_scenario_scope | the overtake, while car1 keeps its lane for the whole scenario | 229 | 10/10 | 0 | 10/10 | 0 |
| keep_phase_scope | car1 changes lane, then keeps lane 2 for its second segment only | 19 | 9/10 (7 d) | 9 | 4/10 | 4 |
| keep_lane_change_from_rest | lane 1 for one segment, lane 2 for the next, windows that tile the plan | 22 | 10/10 | 0 | 10/10 | 0 |
| keep_lane_modifier | the keep_lane() shorthand on car1 during the overtake | 24 | 10/10 | 0 | 4/10 | 8 |
| keep_relational_distance | a keep on the gap between two cars, through space_gap | 20 | 10/10 | 0 | 10/10 | 0 |
| speed_reach_target | from rest, reach 8 m/s by the end of a 3 to 6 s segment | 24 | 3/10 | 0 | 10/10 | 0 |
| speed_relative | ego faster than car1 at the end of a segment | 24 | 10/10 | 0 | 10/10 | 2 |
| speed_rampup_then_hold_timed | reach 6 m/s within 2 to 4 s, then hold it for 3 to 6 s | 40 | 0/10 | 0 | 2/10 | 0 |
| duration_invocation | durations on two invocations, one starting mid-scenario | 38 | 10/10 | 0 | 10/10 | 0 |
| duration_nested | durations on a parallel inside a serial, at two levels | 44 | 10/10 (5 d) | 0 | 10/10 | 2 |
| keep_speed_modifier | the keep_speed() shorthand: reach 5 m/s, then hold it for 3 to 5 s | 34 | 1/10 | 0 | 2/10 | 0 |
| speed_rampup_then_hold | reach 6 m/s, then hold it: needs the speed fix in simulation | 35 | 1/10 | 0 | 10/10 | 0 |
| one_of_nested | a choice: left in one segment, or right and keep that lane; both are planned | 30 | 8/10 | 0 | 10/10 | 0 |
| one_of_first_impossible | a choice whose first alternative is impossible: only planning every path finds a plan | 46 | 8/10 | 0 | 10/10 | 0 |

## Inconsistent specifications, planning only

| example | the contradiction | result | seconds |
|---|---|---|---|
| keep_inconsistent_direct | two lane keeps on one car | no plan | 0.2 |
| keep_inconsistent_parallel | conflicting keeps on parallel branches | no plan | 365.6 |
| keep_inconsistent_nonlocal | impossible only through the interplay over time | no plan | 0.2 |
| duration_conflict_unsat | two segments of at least 3 s inside 5 s | no plan | 1.6 |
