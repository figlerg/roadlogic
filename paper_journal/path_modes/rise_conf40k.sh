#!/usr/bin/env bash
# rise_capped.sh with 40000 instead of 10000 solver conflicts per plan, planning only, into its own folder.
# Checks whether the larger budget trades some diversity for more plans on every spec (out_explore_1211
# showed it on exp_004). The paper data stays in out_journal_cap09 until we decide to switch.
#
#     bash paper_journal/path_modes/rise_conf40k.sh
#
# Log: rise_conf40k.log in the repository root, done when it says "all done".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
O=paper_journal/benchmark/out
DEST=paper_journal/path_modes/out_journal_conf40k
LOG=rise_conf40k.log
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

say "start"
mkdir -p "$DEST"
for k in 4 7 5 2 3 1 6; do echo "exp_00$k"; done | xargs -P 4 -I{} bash -c '
    exp={}; in='"$O"'/$exp/in
    [ -s '"$DEST"'/rise_$exp.json ] && exit 0
    mkdir -p '"$DEST"'/rise_$exp
    DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_SAVE='"$DEST"'/rise_$exp \
        timeout 14400 nice -n 5 python -u paper_journal/path_modes/diverse.py $in/spec.osc rise0.7 50 $in/rule_injection.lp \
        2> /dev/null | grep "^{" > '"$DEST"'/rise_$exp.json
    echo "$(date "+%m-%d %H:%M") planned $exp: $(head -c 300 '"$DEST"'/rise_$exp.json)" >> '"$LOG"'
'
say "all done"
