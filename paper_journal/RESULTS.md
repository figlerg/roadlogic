# What the journal results say

As PDF: [pdf/RESULTS.pdf](pdf/RESULTS.pdf). Rebuild with `bash paper_journal/render_docs.sh`.

One claim per point, each with its evidence. Numbers: Frenetix with the defaults, final benchmark of
2026-12-05, BeamNG on the same plans. All numbers and their derivation:
[RESULTS_detailed.md](RESULTS_detailed.md). Where we are below HSCC and how to frame it:
[BENCHMARK_FRAMING.md](BENCHMARK_FRAMING.md).

How to read the bars: colour is who drove (HSCC grey, Frenetix blue, BeamNG orange, rise0.7 aqua).
Length is positive runs, solid when clean, light when a car skipped a waypoint, hatched when two cars
collided. Light grey: rejected by the monitor. Palest grey: no plan or planning timeout.

## RQ1: the HSCC benchmark still runs and satisfies its specifications

1. **64 of 70 base runs positive, against HSCC's 70.** HSCC's 10/10 on Follow was a monitor bug. With it
   corrected HSCC has 60/70, so we are ahead.
2. **Many positives involve a collision** (hatched), in Frenetix and BeamNG. The monitor checks the
   specification, not safety, and the planner keeps cars apart only at whole seconds. HSCC never checked.
3. **BeamNG drives the same plans**: 41/70 on the base plans, 238 of 291 planned variability runs. It
   fails Overtake + 3rd actor, + fixed lane and + obstacle on the base plans only. Those are ten near
   copies of one plan, so one flaw repeats ten times.

![HSCC's examples and the new ones](plots/result_bars/fig_examples.png)

4. **Variability: about HSCC's positives**, 218 of 350 requested against HSCC's 228, or 191 with the
   Follow bug corrected (13/50 instead of 50/50). BeamNG has 238. Both lose runs to instances without a
   plan or with a planning timeout (palest grey).

![variability](plots/result_bars/fig_variability.png)

5. **Planning is faster on most experiments**, 8.6x on Overtake + fixed lane (45 min to 5 min). Two are
   slower: Dodge obstacle (var.) 12x and Overtake (var.) 1.3x.

![planning time](plots/result_bars/fig_planning.png)

## RQ2: the generated scenarios differ from each other

6. **The base strategy gives almost no variety** (mean similarity 0.78 to 1.00, darker is more varied).
7. **rise0.7 is more varied than the restarts on 6 of 7 scenarios**, with one open solver and no
   restarts. Less varied on Overtake + obstacle (0.94 against 0.83).

![similarity](plots/similarity/fig7_similarity.png)

8. **rise0.7 never fails to plan** (no palest grey in the variability figure above). It has the most
   positives on Overtake + 3rd actor (49) and + fixed lane (23 against 1), but far fewer on Overtake (15
   against 37) and + obstacle (10 against 23). Not analysed yet. In total 210 against 218 of 350.

## RQ3 (new): keep, durations, inconsistency

9. **The seven new examples run in both simulators**, near 10/10 (right panel of the first figure).
   One per feature, see [SELECTED_EXAMPLES.md](SELECTED_EXAMPLES.md).
10. **Inconsistent specifications are detected**: the standard names the problem (ASAM OpenSCENARIO DSL
    2.2.0, 7.6.1 and 7.6.2.3) but gives no way to find it. An unsatisfiable program is an inconsistent
    specification.

| example | the contradiction | time to "no plan" |
|---|---|---|
| keep_inconsistent_direct | two lane keeps on one car | 0.2 s |
| keep_inconsistent_nonlocal | impossible only over time | 0.2 s |
| duration_conflict_unsat | two segments of at least 3 s inside 5 s | 1.6 s |
| keep_inconsistent_parallel | conflicting keeps on parallel branches | 366 s |

11. **No absolute speed example works in Frenetix** (BeamNG passes them). The planner ramps speed in one
    step and Frenetix does not track a target speed. Threat to validity, or leave speed values out.

## Threats to validity

Plans change speed faster than cars can (8 against about 4 m/s per second). Cars are kept apart only at
whole seconds. All cars start from rest. The planner's constants were tuned with Frenetix. Details:
[RESULTS_detailed.md](RESULTS_detailed.md#threats-to-validity).
