#!/usr/bin/env bash
# The BeamNG part of Figure 1: the still, the mp4 and the GIF of the whole run.
#
#     bash paper_journal/beamng/reproduce_figure1.sh            # frames kept from an earlier run are reused
#     FRESH=1 bash paper_journal/beamng/reproduce_figure1.sh    # run BeamNG again first
#
# The BeamNG run needs BeamNG.tech with a renderer and no other BeamNG running (stopping BeamNG kills every
# BeamNG process). The compose step only reads the frames. Output: paper_journal/beamng/figure1/
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
FRAMES=paper_journal/beamng/figure1/side
if [ "${FRESH:-0}" = 1 ] || [ ! -f "$FRAMES/step_0030.png" ]; then
    ROADLOGIC_BEAMNG_GFX=${ROADLOGIC_BEAMNG_GFX:-vk} python paper_journal/beamng/figure1_shot.py --presets side || exit 1
fi
python paper_journal/beamng/figure1_compose.py || exit 1
