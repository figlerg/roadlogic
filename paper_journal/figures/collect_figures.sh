#!/usr/bin/env bash
# Every journal figure under one roof, named after the figure it replaces in the paper, so the folder can go
# to Overleaf as it is. Only copies, each figure is made by the script named next to it.
#
#     bash paper_journal/figures/collect_figures.sh
#
# Names: figNN_ is the figure's number in the HSCC-based draft (OS2Sim_TCPS_journal_version, Fig. 1 to 10).
# An updated figure keeps the draft's file name with _journal appended. A new figure gets a name of its own
# and the number of the figure it belongs with plus a letter. Variants end in _beamng (BeamNG instead of
# Frenetix), _nohscc (without HSCC's own runs), _nobeamng, or _all (the seven new examples too).
#
# Not here, unchanged or drawn in LaTeX: Fig. 3 (TikZ in 4.2_translation_automaton.tex), Fig. 10 (unknown.png). Still to make: Fig. 1 as a whole (CommonRoad and BeamNG side by
# side).
cd "$(dirname "$0")/../.." || exit 1
DEST=paper_journal/figures
P=paper_journal/plots
C=$P/compare
B=paper_journal/beamng/figure1
O=paper_journal/overview

put() {    # put SOURCE NAME
    [ -f "$1" ] || { echo "missing $1, run its script first"; exit 1; }
    cp "$1" "$DEST/$2" || exit 1
}

find "$DEST" -maxdepth 1 -type f ! -name collect_figures.sh -delete

# Fig. 1, working example: the BeamNG half so far (figure1_compose.py), with the run as GIF and video
put $B/beamng_overtake_beside.png             fig01a_working-example_beamng.png
put $B/beamng_overtake.png                    fig01a_working-example_beamng_behind.png
put $B/beamng_overtake.gif                    fig01a_working-example_beamng.gif
put $B/beamng_overtake.mp4                    fig01a_working-example_beamng.mp4
# Fig. 2, overview (reproduce_overview.sh)
put $O/overview_beamng.pdf                    fig02_overview_journal.pdf
put $O/overview.pdf                           fig02_overview_journal_nobeamng.pdf
# Fig. 4, the automaton of the running example (fig05_automaton/reproduce_fig05.sh), also as a TikZ file for \input
put paper_journal/fig05_automaton/automaton.pdf fig04_translation_graph_journal.pdf
put paper_journal/fig05_automaton/automaton_figure.tex fig04_translation_graph_journal.tex
# Fig. 5, ASP model frames of the running example at goal1, goal2, goal3 (model_frames/model_frames.py)
# under model_frames/journal_<step>.pdf, next to the old files/model_frames/<step>.pdf in Overleaf
mkdir -p "$DEST/model_frames"
for t in 0003 0006 0009; do
    put paper_journal/model_frames/frame_$t.pdf model_frames/journal_$t.pdf
done
put paper_journal/model_frames/frames.gif     model_frames/journal_frames.gif
put paper_journal/model_frames/stacked.pdf    model_frames/journal_frames.pdf     # the paper's figure, one PDF
# Fig. 6, base pipeline: outcome and time (compare_paper_figures.py), and the new result bars (results_figs.py)
put $C/journal/vanilla_combined.pdf           fig06_vis_vanilla_timing_journal.pdf
put $C/journal_beamng/vanilla_combined.pdf    fig06_vis_vanilla_timing_journal_beamng.pdf
put $C/journal_all/vanilla_combined.pdf       fig06_vis_vanilla_timing_journal_all.pdf
put $C/journal_all_beamng/vanilla_combined.pdf \
                                              fig06_vis_vanilla_timing_journal_all_beamng.pdf
put $P/result_bars/fig_examples.pdf           fig06a_example_bars.pdf
put $P/result_bars/fig_examples_nohscc.pdf    fig06a_example_bars_nohscc.pdf
put $P/result_bars/fig_planning.pdf           fig06b_planning_time.pdf
put $C/paired/base_all.pdf                    fig06c_outcome_time_paired_all.pdf
# Fig. 7, similarity (similarity_fig.py)
put $P/similarity/fig7_similarity.pdf         fig07_similarity_journal.pdf
put $P/similarity/fig7_similarity_all.pdf     fig07_similarity_journal_all.pdf   # all 14, supplementary material
# Fig. 8, three feedback runs of Scenario 5, CommonRoad and BeamNG (fig08_variability/reproduce_fig08.sh)
put paper_journal/fig08_variability/fig08.pdf fig08_variability_journal.pdf
put paper_journal/fig08_variability/fig08_trails.pdf \
                                              fig08_variability_journal_trails.pdf
put paper_journal/fig08_variability/fig08b_commonroad.pdf fig08b_variability_commonroad.pdf
put paper_journal/fig08_variability/fig08c_beamng.pdf fig08c_variability_beamng.pdf
put paper_journal/fig08_variability/fig08d_beamng.pdf fig08d_variability_beamng.pdf
put paper_journal/fig08_variability/fig08e_beamng.pdf fig08e_variability_beamng.pdf
put paper_journal/fig08_variability/fig08f_beamng.pdf fig08f_variability_beamng.pdf
# the side view (trail_styles.py): j faint and strong at t_1, t_2, g noodle, h solid only at t_2, i dots
for v in j g h i; do
    put paper_journal/fig08_variability/fig08${v}_beamng.pdf fig08${v}_variability_beamng.pdf
done
# Fig. 9, sampled parameters (HSCC's refined strategy, rerun), and the feedback strategy next to it
put $C/journal/fig8_variability_combined_outcome.pdf \
                                              fig09_vis_partitioning_combined_outcome_journal.pdf
put $C/journal_beamng/fig8_variability_combined_outcome.pdf \
                                              fig09_vis_partitioning_combined_outcome_journal_beamng.pdf
put $C/journal_feedback_conf40k/fig8_variability_combined_outcome.pdf \
                                              fig09a_feedback_combined_outcome.pdf
put $C/journal_feedback_conf40k_beamng/fig8_variability_combined_outcome.pdf \
                                              fig09a_feedback_combined_outcome_beamng.pdf
put $C/paired/refined.pdf                     fig09c_refined_paired.pdf
put $C/paired/feedback.pdf                    fig09d_feedback_paired.pdf
put $P/result_bars/fig_variability.pdf        fig09b_variability_bars.pdf
put $P/result_bars/fig_variability_nohscc.pdf fig09b_variability_bars_nohscc.pdf
# tables (paper_tables.py, summary_table.py), the summary where the paper expects it: files/tables/
put $P/tables/paper_tables.tex                tables_journal.tex
mkdir -p "$DEST/tables"
put $P/tables/summary_diversity.tex           tables/summary_diversity.tex
put $P/tables/summary_diversity.csv           tables/summary_diversity.csv
put $P/tables/inconsistency.tex               tables/inconsistency.tex      # RQ3 (inconsistency_table.py)
put $P/tables/inconsistency.csv               tables/inconsistency.csv
ls "$DEST"
