#!/usr/bin/env bash
# Every result figure and table from the saved runs, in dependency order, then collected into paper_journal/figures.
# Plotting only, it never plans or simulates. Safe to run while experiments are still adding results: a scenario
# whose runs are incomplete keeps its earlier data or is left out.
#
#     bash paper_journal/plots/regenerate_results.sh
cd "$(dirname "$0")" || exit 1
source ../../venv/bin/activate
python similarity_data.py > /dev/null || exit 1        # the similarity matrices (Fig. 8, Table 1)
python similarity_fig.py || exit 1                     # Fig. 8
python similarity_fig.py --all || exit 1               # the same for all 14 scenarios (supplementary material)
python summary_table.py || exit 1                      # Table 1
python results_data.py > /dev/null || exit 1        # the outcome counts of the result bars
python results_figs.py || exit 1                       # Fig. 7, Fig. 10, planning time
python compare_paper_figures.py > /dev/null || exit 1  # the HSCC-style outcome and time figures
python paired_fig.py || exit 1                         # Frenetix and BeamNG side by side (Fig. 6c, 9c, 9d)
python inconsistency_table.py || exit 1                # the RQ3 table
bash ../figures/collect_figures.sh > /dev/null || exit 1
echo "results regenerated $(date '+%m-%d %H:%M')"
