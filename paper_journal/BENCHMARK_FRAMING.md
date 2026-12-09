# The HSCC benchmark rerun: where the numbers differ from HSCC, and how to frame it

As PDF: [pdf/BENCHMARK_FRAMING.pdf](pdf/BENCHMARK_FRAMING.pdf). Rebuild with `bash paper_journal/render_docs.sh`.

For the experiments chapter. Numbers are Frenetix with the default settings, from the final benchmark
(2026-12-05, `plots/tables/paper_tables.md`). Every change since HSCC and its effect is in
[benchmark/CHANGES.md](benchmark/CHANGES.md).

## Where we are below HSCC

| exp | HSCC | now | why |
|---|---|---|---|
| 001-b | 10/10 | 8/10 | HSCC's number was wrong. The old monitor accepted every run at t = 0.2 s, ego never changed lane. HSCC's own traces score 0/10 under the current monitor. With the spec fix (a duration on ego's last phase) 8/10. |
| 001-r | 50/50 | 45/50 | Same bug, HSCC's traces score 13/50 under the current monitor. |
| 004-b | 10/10 | 9/10, all 9 skip a waypoint | Plans now end at their last goal instead of two steps later, so they are shorter and tighter. With HSCC's simulation settings ego left the simulation at 5.8 s (0/10). Letting the cars keep driving gives 9/10, but Frenetix cannot follow the tight plan exactly and skips a waypoint. |
| 007-b | 10/10 | 7/10 | Same cause, the plan ends at t = 4 instead of 6. With HSCC's settings the obstacle left before ego passed it (0/10), keep-driving gives 7/10. The remaining 3 negatives are not analysed run by run. |
| 003-r | 39/50 | 36/50, 27 skip a waypoint | The monitor agrees with HSCC on HSCC's traces (39/50), so the difference comes from the new plans and simulation. Small, within what resampling moves. |
| 004-r | 4/12 planned | 1/8 planned | The 100 s planning limit per instance. Planning is slower now (same end-of-plan rule), fewer instances finish. With 600 s: 50/50 planned, 27/50 positive. |
| 005-r | 24/36 | 23/44 | About the same positives, but more instances now have a plan (44 vs 36), so the rate drops (52% vs 67%). The obstacle is now written in pure OS2 instead of injected ASP. |

Better: 002-r (35 to 37). Equal: 002-b, 003-b, 005-b, 006-b, 006-r, 007-r.

## Framing: three honest categories

1. **Corrections.** The HSCC monitor accepted exp_001 wrongly. Against HSCC's numbers corrected for
   this bug, the current tool is ahead: base 64/70 vs 60/70, variability 218 positives of 291 planned vs
   191 of 287.
2. **Stricter semantics with a cost.** Plans end exactly at their last goal. That is cleaner and planning
   is 2 to 8 times faster, but plans are tighter: skipped waypoints (004-b, 003-r), and slower proofs that
   no plan exists, which hits the time-limited 004-r.
3. **Known limits, as threats to validity.** The planner allows speed changes of 8 m/s per second (cars
   manage about 4) and keeps cars apart only at whole seconds. That causes the skipped waypoints, the
   collisions, and BeamNG's results on 003-b and 005-b, where the 10 near-identical base plans share
   one flaw. Limiting the planner to 4 m/s per second helps most examples but breaks exp_002, so it stays
   off. Report the 600 s exp_004-r result next to the 100 s one.
