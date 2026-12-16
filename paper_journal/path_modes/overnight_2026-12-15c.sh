#!/usr/bin/env bash
# Night of 2026-12-15, version c (replaces b while b's step 1 runs on: it waits for that time_judge.py to end), one job at a time on an idle machine, the jobs whose
# times go into the paper first, all stopped at the end time:
# 1. BeamNG's instrumentation and monitoring times for the ten experiments not yet timed idle (time_judge.py)
# 2. the refined (sampling) strategy again, planning only (ROADLOGIC_BENCH_PLAN_ONLY), into benchmark/out_idle,
#    for idle planning times: exp_001_b, 006, 005, 002, 007, 003 (exp_004_b, 3.5 h, after step 3)
# 3. the conf40k feedback planning of exp_007 and exp_004 again (out_journal_conf40k_idle), if the evening run
#    (idle_2026-12-15b.sh) did not finish them
# 4. the table and the figures from the new times (summary_table, compare_paper_figures, paired_fig, collect)
# 5. exp_004_b as in 2, then BeamNG on the feedback plans of the new examples (rerun_damage.sh conf40k_new,
#    resumable on a later night), then the table and figures again
#
#     bash paper_journal/path_modes/overnight_2026-12-15c.sh [end, default 09:45]
#
# Log: overnight_2026-12-15.log in the repository root.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=overnight_2026-12-15.log
B=paper_journal/benchmark/out
FBI=paper_journal/path_modes/out_journal_conf40k_idle
TASKKILL=/mnt/c/Windows/System32/taskkill.exe
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

END=${1:-09:45}
end_at=$(date -d "$END" +%s)
[ "$end_at" -le "$(date +%s)" ] && end_at=$(date -d "tomorrow $END" +%s)
left() { echo $(( end_at - $(date +%s) )); }

until_end() {   # run a command in its own process group, stop the whole group at the end time
    setsid "$@" &
    local pid=$!
    while kill -0 "$pid" 2> /dev/null; do
        if [ "$(left)" -le 0 ]; then
            kill -TERM -- -"$pid" 2> /dev/null
            sleep 10
            kill -KILL -- -"$pid" 2> /dev/null
            break
        fi
        sleep 20
    done
    wait "$pid" 2> /dev/null
}

figures() {
    python paper_journal/plots/summary_table.py >> "$LOG" 2>&1
    python paper_journal/plots/compare_paper_figures.py > /dev/null 2>&1
    python paper_journal/plots/paired_fig.py > /dev/null 2>&1
    bash paper_journal/figures/collect_figures.sh > /dev/null 2>&1
    say "table and figures regenerated"
}

# 1, started by version b and left running: wait for it
say "(c) waiting for the running BeamNG timing (time_judge.py), stopping at $END"
while ps -eo args | grep -q "[t]ime_judge.py"; do sleep 30; done
say "BeamNG timing done"

# 2
refined() {
    [ "$(left)" -le 300 ] && return
    ( export ROADLOGIC_BENCH_OUT=paper_journal/benchmark/out_idle ROADLOGIC_BENCH_PLAN_ONLY=1
      until_end python paper_journal/benchmark/run_benchmark.py --workers 1 --sim-jobs 1 --only "$@" >> "$LOG" 2>&1 )
    say "refined planning timed: $*"
}
refined exp_001_b exp_006_b exp_005_b exp_002_b exp_007_b exp_003_b

# 3
for exp in exp_007 exp_004; do
    [ -s "$FBI/rise_$exp.json" ] && continue
    [ "$(left)" -le 300 ] && break
    ( export DIVERSE_CAP=0.9 DIVERSE_EXTRA=-1 DIVERSE_CONFLICTS=40000 DIVERSE_SAVE="$FBI/rise_$exp"
      until_end bash -c "python -u paper_journal/path_modes/diverse.py $B/$exp/in/spec.osc rise0.7 50 \
        $B/$exp/in/rule_injection.lp 2> /dev/null | grep '^{' > $FBI/rise_$exp.json" )
    [ -s "$FBI/rise_$exp.json" ] && say "feedback timed $exp" || { rm -f "$FBI/rise_$exp.json"; say "feedback $exp stopped"; }
done

# 4
figures

# 5, new results before the one remaining timing: BeamNG on the new feedback plans, then refined exp_004_b
if [ "$(left)" -gt 600 ]; then
    until_end bash paper_journal/beamng/rerun_damage.sh conf40k_new
    say "BeamNG on the new feedback plans: $(tail -1 rerun_damage.log)"
fi
"$TASKKILL" /IM BeamNG.tech.x64.exe /F > /dev/null 2>&1
python paper_journal/plots/results_data.py >> "$LOG" 2>&1
refined exp_004_b
figures
[ "$(left)" -le 0 ] && say "(c) stopped at the end time" || say "(c) all done"
