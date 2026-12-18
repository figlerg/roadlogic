# Supplementary material

Supplementary material of "Declarative Scenario-based Testing with RoadLogic" (ACM TCPS).
The full replication package is the branch `artifact-tcps` of https://github.com/figlerg/roadlogic.

| File | Content |
|---|---|
| `similarity_all_scenarios.pdf` | Figure 8 for all 14 scenarios: pairwise footprint similarity of the plans per scenario (columns, numbered as in Table 1) and strategy (rows, base, refined, feedback). Below each heatmap the mean pairwise similarity and, in parentheses, the number of plans. |
| `similarity_matrices/<strategy>_<id>.txt` | The same matrices as numbers, one row per plan, for strategy `base`, `refined` or `feedback` and scenario `001` to `014`. |
| `table1_similarity_plans_time.csv` | Table 1 with full precision: mean similarity, number of plans, total planning time in seconds and planning time per plan, per scenario and strategy. |
| `inconsistent_specifications.csv` | The four inconsistent specifications of the evaluation: kind, reason, result, horizon reached, horizon bound and time to the verdict in seconds. |

Scenario numbers: 001 Follow, 002 Overtake, 003 Overtake + 3rd actor, 004 Overtake + fixed lane,
005 Overtake + obstacle, 006 Change lane, 007 Dodge obstacle, 008 Running example, 009 Keep, one behavior,
010 Keep on a gap, 011 Relative speed, 012 Nested durations, 013 One_of, both possible, 014 One_of, first impossible.
The specifications themselves are in `paper_journal/benchmark_suite` of the replication package.

All files are produced from the saved results by `paper_journal/supplementary/collect_supplementary.sh`.
