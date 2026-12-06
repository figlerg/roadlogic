#!/bin/bash
# Overnight on an idle machine, one phase after the other (about 12 hours):
#   1. the test suites                                                                (about 10 min)
#   2. the benchmark rerun on the current code, then results.md. The previous out/ is moved to
#      out_before_<date>/ first                                                       (about 4 to 5 h)
#   3. BeamNG on the plans of the experiments without variability, 10 each            (about 6 h)
#   4. BeamNG on 10 instances of each variability experiment, last so it can be cut   (about 1.5 h)
# Needs: Windows logged in (BeamNG starts on the Windows side), the machine awake.
#
# Start it from the repository root with
#     bash paper_journal/overnight_benchmark.sh start
# It checks the setup, starts itself in the background (survives closing the terminal) and shows the log for
# the first minute. Ctrl-C there only stops the watching. Later: tail -f overnight_benchmark.log
cd "$(dirname "$0")/.." || exit 1

if [ "$1" = "start" ]; then
    [ -e overnight_benchmark.log ] && mv overnight_benchmark.log "overnight_benchmark.$(date +%F_%H%M%S).log"
    nohup bash paper_journal/overnight_benchmark.sh > overnight_benchmark.log 2>&1 &
    echo "started in the background, process $!. The log for the first minute:"
    echo
    timeout 60 tail -f overnight_benchmark.log
    echo
    if kill -0 $! 2>/dev/null; then
        echo "still running (process $!). Watch it with: tail -f overnight_benchmark.log"
    else
        echo "IT STOPPED. Read overnight_benchmark.log"
    fi
    exit 0
fi

source venv/bin/activate || exit 1
DAY=$(date +%F)
B=paper_journal/benchmark
LOG=paper_journal/checks_$DAY
mkdir -p "$LOG" || exit 1

echo "$(date +%T) setup check"
echo "    branch $(git branch --show-current), python $(python --version 2>&1)"
python -c "import clingo, commonroad, beamngpy; import planning.Planner" || { echo "    imports FAILED"; exit 1; }
[ -e $B/out_before_$DAY ] && { echo "    $B/out_before_$DAY exists already, phase 2 would stop. Move it away first"; exit 1; }
ls -d /mnt/c/Users/*/BeamNG/BeamNG.tech.v0.38.5.0 > /dev/null 2>&1 || [ -n "$ROADLOGIC_BEAMNG_HOME" ] \
    || { echo "    BeamNG.tech not found, phase 3 would fail"; exit 1; }
echo "    imports, BeamNG found: ok. Free disk $(df -h . | awk 'NR==2 {print $4}')"

for f in run_speed_tests run_keep_tests run_duration_tests run_path_tests run_monitor_tests; do
    echo "$(date +%T) 1: $f"
    timeout 3000 python tests/$f.py > "$LOG/$f.txt" 2>&1
    echo "    $(grep -E 'passed' "$LOG/$f.txt" | tail -1)"
done

echo "$(date +%T) 2: benchmark rerun"
[ -e $B/out_before_$DAY ] && { echo "$B/out_before_$DAY exists already, not moving out/"; exit 1; }
mv $B/out $B/out_before_$DAY || exit 1
python $B/run_benchmark.py --workers 3 --sim-jobs 3
python $B/report.py > /dev/null 2>&1      # writes results.md
echo "$(date +%T) 2 done"

echo "$(date +%T) 3: BeamNG"
PLAIN=$(ls -d $B/out/*/ | grep -v "_b/$")
python paper_journal/beamng/run_beamng.py $PLAIN --results paper_journal/beamng/beamng_${DAY}_plain.jsonl
echo "$(date +%T) 4: BeamNG, variability"
VARIABILITY=$(ls -d $B/out/*_b/)
python paper_journal/beamng/run_beamng.py $VARIABILITY --per-exp 10 --results paper_journal/beamng/beamng_${DAY}_variability.jsonl
echo "$(date +%T) all done"
