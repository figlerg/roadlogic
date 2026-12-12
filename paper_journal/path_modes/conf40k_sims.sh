#!/usr/bin/env bash
# After rise_conf40k.sh: the conf40k plans simulated in Frenetix (out/exp_00k_conf40k, run_rise.py) and then in
# BeamNG (rerun_damage.sh conf40k), in folders of their own, so the paper data is untouched.
#
#     bash paper_journal/path_modes/conf40k_sims.sh
#
# Log: conf40k_sims.log in the repository root, done when it says "all done". BeamNG logs to rerun_damage.log.
cd "$(dirname "$0")/../.." || exit 1
source venv/bin/activate
LOG=conf40k_sims.log
say() { echo "$(date '+%m-%d %H:%M') $*" >> "$LOG"; }

say "waiting for rise_conf40k.sh"
until grep -q "all done" rise_conf40k.log 2> /dev/null; do sleep 300; done
say "planning done, Frenetix"
nice -n 5 python paper_journal/benchmark/run_rise.py --plans paper_journal/path_modes/out_journal_conf40k \
    --suffix conf40k --cr-scenario cr_scenarios/threelanes_long.xml --sim-jobs 3 >> "$LOG" 2>&1 || say "Frenetix FAILED"
say "Frenetix done, BeamNG"
bash paper_journal/beamng/rerun_damage.sh conf40k
say "all done"
