#!/usr/bin/env bash
# BeamNG frames of the three plans of the new Fig. 8, with the Figure 1 recorder (paper_journal/beamng/
# figure1_shot.py), cars painted like the CommonRoad plots: ego purple, car1 green, the obstacle red.
# Needs BeamNG.tech (see run_beamng.py), about 10 minutes a run.
#   beamng_<plan>/{side,wide,fixed_oblique}  gridmap_v2, the benchmark's level (variant a)
#   beamng_c_<plan>/fixed_angle               automation_test_track, afternoon sun (variants c to f)
#   beamng_side_<plan>/view_side              automation_test_track from the side, with the start (variants g to j)
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
PAINT="ego=0.5,0,1 car1=0.5,1,0.7 obstacle=1,0,0"
for plan in 0001 0007 0008; do
    plan_pkl=paper_journal/benchmark/out/exp_005_conf40k/serialized_models/$plan.pkl
    python paper_journal/beamng/figure1_shot.py --plan $plan_pkl --out paper_journal/fig08_variability/beamng_$plan \
        --presets side wide fixed_oblique --paint $PAINT || exit 1
    python paper_journal/beamng/figure1_shot.py --plan $plan_pkl --out paper_journal/fig08_variability/beamng_c_$plan \
        --level automation_test_track --presets fixed_angle --tod 0.2 --paint $PAINT || exit 1
    python paper_journal/beamng/figure1_shot.py --plan $plan_pkl --out paper_journal/fig08_variability/beamng_side_$plan \
        --level automation_test_track --presets view_side --tod 0.2 --paint $PAINT || exit 1
done
