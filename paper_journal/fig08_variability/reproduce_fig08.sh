#!/usr/bin/env bash
# The new Fig. 8 from the saved runs, all variants. BeamNG frames come from shots.sh (needs BeamNG), run first
# when they are missing or with FRESH=1.
#   a  fig08.pdf         gridmap_v2 stills beside the HSCC-style traces
#      fig08_trails.pdf  gridmap_v2 trails below the traces
#   b  fig08b_commonroad.pdf  the three CommonRoad traces, t_1, t_2 at the planned waypoints instead of dots
#      (b's BeamNG half, gridmap_v2 with its scenery, was rejected: the level's far buildings float in the air)
#   c  fig08c_beamng.pdf  the three BeamNG runs on automation_test_track, opacity rising with time
#   d  fig08d_beamng.pdf  the same, faint every second and strong at t_1, t_2, labelled like b
#   e, f  fig08e/f_beamng.pdf  d cut to the road (stacked) or side by side
#   g to j  the side view with its start and sky (trail_styles.py): g noodle, h solid cars only at t_2,
#      i dots every 0.3 s (denser is slower), j faint every second and strong at t_1, t_2
#
#     bash paper_journal/fig08_variability/reproduce_fig08.sh
cd "$(dirname "$0")" || exit 1
source ../../venv/bin/activate
if [ "${FRESH:-0}" = 1 ] || [ ! -d beamng_side_0008/view_side ]; then bash shots.sh || exit 1; fi
python traces.py || exit 1
python traces.py --variant b || exit 1
python stills.py || exit 1
python trails.py || exit 1
python fig08_beamng.py || exit 1
python trail_styles.py --frames "beamng_side_{plan}/view_side" --compose || exit 1
for f in fig08 fig08_trails fig08b_commonroad; do
    pdflatex -interaction=nonstopmode -halt-on-error $f.tex > /dev/null || { tail -20 $f.log; exit 1; }
    pdftoppm -png -r 300 -singlefile $f.pdf $f
    rm -f $f.aux $f.log
done
