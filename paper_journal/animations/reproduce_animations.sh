#!/usr/bin/env bash
# The animations linked from the paper (Section 3.6), one file per figure and simulator, named after the
# figure's number and LaTeX label. Plotting only, from saved runs. BeamNG frames come from the shot scripts,
# which need BeamNG.tech, and are recorded only when missing or with FRESH=1.
#
#   fig01_working-example_commonroad.gif  Fig. 1, HSCC's animation (paper/animations/Fig_1.gif)
#   fig01_working-example_beamng.{gif,mp4} Fig. 1's plan in BeamNG.tech (paper_journal/beamng/figure1_compose.py)
#   fig04_unknown_commonroad.gif           Fig. 4, HSCC's animation (paper/animations/Fig_9.gif)
#   fig06_asp-model-frames.gif             Fig. 6, every time step of the plan (paper_journal/model_frames)
#   fig09_var_{a,b,c}_commonroad.gif       Fig. 9, the three plans from the top, CommonRoad (animate_commonroad.py)
#   fig09_var_{a,b,c}_beamng.{gif,mp4}     the same plans in BeamNG.tech, the side view of the figure
#
#     bash paper_journal/animations/reproduce_animations.sh
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
OUT=paper_journal/animations

# Fig. 1 and Fig. 4 are unchanged from HSCC, whose artifact (branch artifact-hscc26) reproduces them
cp paper/animations/Fig_1.gif $OUT/fig01_working-example_commonroad.gif || exit 1
cp paper/animations/Fig_9.gif $OUT/fig04_unknown_commonroad.gif || exit 1

# Fig. 1 in BeamNG.tech
if [ "${FRESH:-0}" = 1 ] || [ ! -d paper_journal/beamng/figure1/side ]; then
    ROADLOGIC_BEAMNG_GFX=${ROADLOGIC_BEAMNG_GFX:-vk} python paper_journal/beamng/figure1_shot.py --presets side || exit 1
fi
python -c "
import sys; sys.path.insert(0, 'paper_journal/beamng')
import figure1_compose as F
print(*F.videos('paper_journal/beamng/figure1/side', '$OUT', name='fig01_working-example_beamng'))" || exit 1

# Fig. 6
python paper_journal/model_frames/model_frames.py || exit 1
cp paper_journal/model_frames/frames.gif $OUT/fig06_asp-model-frames.gif || exit 1

# Fig. 9, CommonRoad
python $OUT/animate_commonroad.py --out $OUT || exit 1

# Fig. 9, BeamNG.tech: the frames of the figure's side view, cropped to its rows (sky to just below the road)
if [ "${FRESH:-0}" = 1 ] || [ ! -d paper_journal/fig08_variability/beamng_side_0008/view_side ]; then
    bash paper_journal/fig08_variability/shots.sh || exit 1
fi
python -c "
import sys; sys.path.insert(0, 'paper_journal/beamng')
import figure1_compose as F
for row, plan in zip('abc', ['0001', '0007', '0008']):
    print(*F.videos(f'paper_journal/fig08_variability/beamng_side_{plan}/view_side', '$OUT',
                    crop=(0, 90, 2400, 690), name=f'fig09_var_{row}_beamng'))" || exit 1
