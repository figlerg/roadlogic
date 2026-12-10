#!/usr/bin/env bash
# rise0.7 with the bound capped at 0.9 and no limit on extra horizons (up to the planner's 25 steps), for the
# paper: every pair of plans is at most 0.9 similar, and a horizon whose plans are used up hands over to the
# next one instead of filling the quota with near copies (tests/demo.ipynb, section 13b).
#
#     bash paper_journal/path_modes/rise_capped.sh
#
# 1. moves benchmark/out/exp_00k_rise (uncapped plans, their Frenetix and BeamNG runs) to exp_00k_rise_uncapped
# 2. plans 50 per experiment into path_modes/out_journal_cap09/ (2 at a time, BeamNG may run in parallel)
# 3. simulates them in Frenetix into benchmark/out/exp_00k_rise (run_rise.py)
# BeamNG on them is the rise group of paper_journal/beamng/rerun_damage.sh, which comes last in its queue.
# Log: rise_capped.log in the repository root, done when it says "all done".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
O=paper_journal/benchmark/out
DEST=paper_journal/path_modes/out_journal_cap09
LOG=rise_capped.log
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

say "start"
for k in 1 2 3 4 5 6 7; do
    if [ -d "$O/exp_00${k}_rise" ] && [ ! -d "$O/exp_00${k}_rise_uncapped" ]; then
        mv "$O/exp_00${k}_rise" "$O/exp_00${k}_rise_uncapped" || exit 1
    fi
done
mkdir -p "$DEST"
for k in 4 2 5 3 1 6 7; do echo "exp_00$k"; done | xargs -P 2 -I{} bash -c '
    exp={}; in='"$O"'/$exp/in
    [ -s '"$DEST"'/rise_$exp.json ] && exit 0
    mkdir -p '"$DEST"'/rise_$exp
    DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=10000 DIVERSE_SAVE='"$DEST"'/rise_$exp \
        timeout 14400 nice -n 5 python -u paper_journal/path_modes/diverse.py $in/spec.osc rise0.7 50 $in/rule_injection.lp \
        2> /dev/null | grep "^{" > '"$DEST"'/rise_$exp.json
    echo "$(date "+%m-%d %H:%M") planned $exp: $(head -c 160 '"$DEST"'/rise_$exp.json)" >> '"$LOG"'
'
say "planning done, simulating in Frenetix"
nice -n 5 python paper_journal/benchmark/run_rise.py --plans "$DEST" --sim-jobs 3 >> "$LOG" 2>&1
say "all done"
