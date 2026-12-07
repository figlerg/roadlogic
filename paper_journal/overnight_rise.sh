#!/bin/bash
# One night on an idle machine, each phase usable on its own if the next does not finish:
#   1. Frenetix on the rise0.7 plans, 7 specs x 50 (run_rise.py, about 1 hour)
#   2. BeamNG on the spec variants of the new examples (tuning/overnight_beamng.sh, about 4 hours)
#   3. BeamNG on the first 10 rise0.7 plans of each spec (about 3.5 hours)
#   4. BeamNG on the remaining rise0.7 plans (about 14 hours, rerun on the next night, --skip-done resumes)
# Run from the repository root:  nohup bash paper_journal/overnight_rise.sh > overnight_rise.log 2>&1 &
cd "$(dirname "$0")/.." || exit 1
source venv/bin/activate || exit 1
O=paper_journal/benchmark/out
R=paper_journal/beamng/beamng_$(date +%F)_rise.jsonl
RISE="$O/exp_001_rise $O/exp_002_rise $O/exp_003_rise $O/exp_004_rise $O/exp_005_rise $O/exp_006_rise $O/exp_007_rise"
echo "$(date +%T) phase 1: Frenetix on the rise0.7 plans"
if [ ! -f $O/exp_007_rise/sim_default/summary_log.json ] || [ "$1" = "--redo-frenetix" ]; then
  python paper_journal/benchmark/run_rise.py || echo "FAILED phase 1"
fi
echo "$(date +%T) phase 2: BeamNG on the spec variants"
bash paper_journal/tuning/overnight_beamng.sh || echo "FAILED phase 2"
echo "$(date +%T) phase 3: BeamNG, first 10 rise0.7 plans per spec"
python paper_journal/beamng/run_beamng.py $RISE --per-exp 10 --skip-done --results "${R%.jsonl}_first10.jsonl" || echo "FAILED phase 3"
echo "$(date +%T) phase 4: BeamNG, all rise0.7 plans"
python paper_journal/beamng/run_beamng.py $RISE --skip-done --results "$R" || echo "FAILED phase 4"
echo "$(date +%T) all done"
