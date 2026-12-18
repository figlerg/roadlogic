#!/usr/bin/env bash
# The supplementary material of the TCPS paper, from the saved results. Copies only, every file is made by the
# script named next to it (run paper_journal/plots/regenerate_results.sh first for fresh figures).
#
#     bash paper_journal/supplementary/collect_supplementary.sh [destination, default paper_journal/supplementary]
cd "$(dirname "$0")/../.." || exit 1
OUT=${1:-paper_journal/supplementary}
P=paper_journal/plots
mkdir -p "$OUT/similarity_matrices" || exit 1

# the similarity matrices of all 14 scenarios (RQ2), as a figure (similarity_fig.py --all) and as numbers
# (similarity_data.py), named after the strategy and the scenario's number in Table 1
cp $P/similarity/fig7_similarity_all.pdf "$OUT/similarity_all_scenarios.pdf" || exit 1
names=(exp_001 exp_002 exp_003 exp_004 exp_005 exp_006 exp_007 keep_duration_phase keep_phase_scope
       keep_relational_distance speed_relative duration_nested one_of_nested one_of_first_impossible)
for i in "${!names[@]}"; do
    id=$(printf "%03d" $((i + 1)))
    cp "$P/similarity/base_${names[$i]}.txt" "$OUT/similarity_matrices/base_$id.txt" || exit 1
    cp "$P/similarity/restarts_${names[$i]}.txt" "$OUT/similarity_matrices/refined_$id.txt" || exit 1
    cp "$P/similarity/rise_${names[$i]}.txt" "$OUT/similarity_matrices/feedback_$id.txt" || exit 1
done
# Table 1 (summary_table.py) and the inconsistent specifications (inconsistency_table.py) as CSV
# named as in the paper (feedback) and in paper_journal/benchmark_suite (inconsistent_*.osc)
sed '1s/diversity_/feedback_/g' $P/tables/summary_diversity.csv > "$OUT/table1_similarity_plans_time.csv" || exit 1
sed -e 's/^keep_inconsistent_\([a-z]*\),/inconsistent_\1.osc,/' -e 's/^duration_conflict_unsat,/inconsistent_duration.osc,/' \
    $P/tables/inconsistency.csv > "$OUT/inconsistent_specifications.csv" || exit 1
ls "$OUT" | wc -l
