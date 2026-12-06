#!/bin/bash
# exp_004_b with 600 s planning time per instance instead of the paper's 100 s, into
# paper_journal/benchmark/out_exp004b_600s/ (the benchmark's out/ is not touched). Shows whether the
# 0/7 or 1/8 of the benchmark comes from the time limit: with 100 s only the instances that plan quickly
# finish, and HSCC's 4 positive instances do not. Up to about 9 hours.
#
# Start it from the repository root with
#     bash paper_journal/overnight_exp004b.sh start
cd "$(dirname "$0")/.." || exit 1

if [ "$1" = "start" ]; then
    [ -e overnight_exp004b.log ] && mv overnight_exp004b.log "overnight_exp004b.$(date +%F_%H%M%S).log"
    nohup bash paper_journal/overnight_exp004b.sh > overnight_exp004b.log 2>&1 &
    echo "started in the background, process $!. The log for the first minute:"
    echo
    timeout 60 tail -f overnight_exp004b.log
    echo
    if kill -0 $! 2>/dev/null; then
        echo "still running (process $!). Watch it with: tail -f overnight_exp004b.log"
    else
        echo "IT STOPPED. Read overnight_exp004b.log"
    fi
    exit 0
fi

source venv/bin/activate || exit 1
B=paper_journal/benchmark
export ROADLOGIC_BENCH_OUT=$PWD/$B/out_exp004b_600s
export ROADLOGIC_VARIABILITY_TIME_LIMIT=600
[ -e "$ROADLOGIC_BENCH_OUT" ] && { echo "$ROADLOGIC_BENCH_OUT exists already, move it away first"; exit 1; }
echo "$(date +%T) setup: branch $(git branch --show-current), output $ROADLOGIC_BENCH_OUT, limit 600 s"
python -c "import planning.Planner" || { echo "imports FAILED"; exit 1; }
echo "$(date +%T) exp_004_b, 50 instances, planning then simulation (a line per planned instance in log.txt)"
python $B/run_benchmark.py --only exp_004_b --sim-jobs 3
python - <<'PY'
import json, os
d = os.environ["ROADLOGIC_BENCH_OUT"] + "/exp_004_b/sim_default/summary_log.json"
s = json.load(open(d)) if os.path.exists(d) else {}
print("planned", s.get("successful_runs"), "timeouts", s.get("num_timeout"), "positive", s.get("num_positive_traces"))
PY
echo "$(date +%T) all done"
