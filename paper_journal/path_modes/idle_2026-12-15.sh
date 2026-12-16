#!/usr/bin/env bash
# A free afternoon slot of at most END_MIN minutes, one job at a time on an idle machine:
# 1. the inconsistency check (benchmark/inconsistency.py) and its table, for final RQ3 times
# 2. the conf40k feedback planning of the fast HSCC scenarios again, for idle times only: the plans are
#    deterministic (conflict budget), so out_journal_conf40k_idle/rise_exp_00k.json must match
#    out_journal_conf40k in plans and similarity, only the seconds differ
# Log: idle_2026-12-15.log in the repository root.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=idle_2026-12-15.log
END_MIN=${1:-110}
end_at=$(( $(date +%s) + END_MIN * 60 ))
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }
left() { echo $(( end_at - $(date +%s) )); }
say "start, stopping by $(date -d @$end_at '+%H:%M')"

timeout "$(left)" python paper_journal/benchmark/inconsistency.py >> "$LOG" 2>&1
python paper_journal/plots/inconsistency_table.py >> "$LOG" 2>&1
say "inconsistency check done"

B=paper_journal/benchmark/out
DEST=paper_journal/path_modes/out_journal_conf40k_idle
mkdir -p "$DEST"
for exp in exp_006 exp_001 exp_003 exp_002; do
    [ "$(left)" -le 60 ] && { say "out of time before $exp"; break; }
    DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_SAVE="$DEST/rise_$exp" \
        timeout "$(left)" python -u paper_journal/path_modes/diverse.py $B/$exp/in/spec.osc rise0.7 50 \
        $B/$exp/in/rule_injection.lp 2> /dev/null | grep "^{" > "$DEST/rise_$exp.json"
    if [ -s "$DEST/rise_$exp.json" ]; then say "timed $exp: $(head -c 220 "$DEST/rise_$exp.json")"
    else rm -f "$DEST/rise_$exp.json"; say "stopped during $exp"; fi
done
say "all done"
