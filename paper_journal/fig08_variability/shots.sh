#!/usr/bin/env bash
# BeamNG frames of the three plans of the new Fig. 8, with the Figure 1 recorder (paper_journal/beamng/
# figure1_shot.py), cars painted like the CommonRoad plots: ego purple, car1 green, the obstacle red.
# Needs BeamNG.tech (see run_beamng.py). Writes beamng_<plan>/{side,wide}/step_NNNN.png, about 10 minutes a plan.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
for plan in 0001 0007 0008; do
    python paper_journal/beamng/figure1_shot.py \
        --plan paper_journal/benchmark/out/exp_005_conf40k/serialized_models/$plan.pkl \
        --out paper_journal/fig08_variability/beamng_$plan --presets side wide \
        --paint ego=0.5,0,1 car1=0.5,1,0.7 obstacle=1,0,0 || exit 1
done
