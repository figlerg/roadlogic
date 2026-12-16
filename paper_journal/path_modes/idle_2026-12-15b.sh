#!/usr/bin/env bash
# The rest of the evening before overnight_2026-12-15.sh (23:00): the conf40k feedback planning of exp_004 and
# exp_007 again, for idle times only (one core, only light browser work beside it), stopped by 22:55.
# As idle_2026-12-15.sh, the plans must match out_journal_conf40k. Log: idle_2026-12-15.log.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=idle_2026-12-15.log
B=paper_journal/benchmark/out
DEST=paper_journal/path_modes/out_journal_conf40k_idle
end_at=$(date -d 22:55 +%s)
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }
left() { echo $(( end_at - $(date +%s) )); }
say "(b) start, stopping by 22:55"
for exp in exp_004 exp_007; do
    [ "$(left)" -le 60 ] && { say "out of time before $exp"; break; }
    DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_SAVE="$DEST/rise_$exp" \
        timeout "$(left)" python -u paper_journal/path_modes/diverse.py $B/$exp/in/spec.osc rise0.7 50 \
        $B/$exp/in/rule_injection.lp 2> /dev/null | grep "^{" > "$DEST/rise_$exp.json"
    if [ -s "$DEST/rise_$exp.json" ]; then say "timed $exp: $(head -c 200 "$DEST/rise_$exp.json")"
    else rm -f "$DEST/rise_$exp.json"; say "stopped during $exp"; fi
done
python paper_journal/plots/summary_table.py >> "$LOG" 2>&1
bash paper_journal/figures/collect_figures.sh > /dev/null 2>&1
say "(b) all done"
