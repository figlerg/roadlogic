#!/bin/bash
# Waits for the exp_004_b run (process given as $1) to end, then BeamNG on every instance of every variability
# experiment, reusing traces that exist (--skip-done, so it can be stopped and restarted). About 8 hours.
cd "$(dirname "$0")/../.." || exit 1
while kill -0 "$1" 2>/dev/null; do sleep 60; done
source venv/bin/activate || exit 1
echo "$(date +%T) BeamNG, all variability instances"
python paper_journal/beamng/run_beamng.py $(ls -d paper_journal/benchmark/out/*_b/) --skip-done \
    --results paper_journal/beamng/beamng_$(date +%F)_variability_all.jsonl
echo "$(date +%T) all done"
