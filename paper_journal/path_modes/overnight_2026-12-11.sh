#!/usr/bin/env bash
# Night of 2026-12-11, after the BeamNG runs on the capped diverse plans (rerun_damage.sh rise):
#
# 1. the paper's data from the current results: results_data.py, similarity_data.py (capped plans) and
#    paper_tables.py. Data only, the figures are drawn and checked by hand.
# 2. a small study of the diverse search settings on the two weakest specs, planning only, each run limited
#    to WALL seconds (DIVERSE_WALL) so all settings get the same time. The current setting runs again as the
#    baseline under the same load. Settings, all rise0.7 with the cap at 0.9 and no horizon limit unless noted:
#      base     the current paper setting (10000 conflicts per plan)
#      heur     clingo's domain heuristic prefers cells earlier plans left empty, the guided search of
#               Eiter et al. 2013 (online method with heuristics)
#      forget   the solver forgets variable scores and saved signs after each plan
#      conf40k  4x the conflict budget per plan
#      cap095   the bound may loosen up to 0.95
#    Results: path_modes/out_explore_1211/<setting>_<exp>.json and the plans next to it.
#
#     bash paper_journal/path_modes/overnight_2026-12-11.sh <pid of rerun_damage.sh>
#
# Log: overnight_2026-12-11.log in the repository root, done when it says "all done".
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
WAIT_PID=${1:?pid of the running rerun_damage.sh}
LOG=overnight_2026-12-11.log
DEST=paper_journal/path_modes/out_explore_1211
WALL=5400
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

say "waiting for rerun_damage.sh ($WAIT_PID)"
while kill -0 "$WAIT_PID" 2> /dev/null; do sleep 120; done
say "BeamNG done: $(tail -1 rerun_damage.log)"

for script in results_data similarity_data paper_tables; do
    python paper_journal/plots/$script.py >> "$LOG" 2>&1 && say "$script done" || say "$script FAILED"
done

mkdir -p "$DEST"
printf '%s\n' "heur exp_004" "base exp_004" "forget exp_004" "conf40k exp_004" "heur exp_007" "base exp_007" \
    "cap095 exp_004" | xargs -P 2 -L 1 bash -c '
    setting=$0 exp=$1 in=paper_journal/benchmark/out/$exp/in out='"$DEST"'/${setting}_$exp
    [ -s $out.json ] && exit 0
    env=(DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=10000 DIVERSE_WALL='"$WALL"' DIVERSE_SAVE=$out)
    case $setting in
        heur) env+=(DIVERSE_HEUR=1) ;;
        forget) env+=(DIVERSE_FORGET=varScores,signs) ;;
        conf40k) env+=(DIVERSE_CONFLICTS=40000) ;;
        cap095) env+=(DIVERSE_CAP=0.95) ;;
    esac
    env "${env[@]}" timeout $(('"$WALL"' + 3600)) nice -n 5 python -u paper_journal/path_modes/diverse.py \
        $in/spec.osc rise0.7 50 $in/rule_injection.lp 2> /dev/null | grep "^{" > $out.json
    echo "$(date "+%m-%d %H:%M") $setting $exp: $(head -c 300 $out.json)" >> '"$LOG"'
'
say "all done"
