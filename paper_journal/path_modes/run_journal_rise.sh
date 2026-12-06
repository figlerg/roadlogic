#!/bin/bash
# rise0.7 (10000 conflicts) on the benchmark's own specs (paper_journal/benchmark/out/<exp>/in, with the
# exp_001 fix), 50 plans, plans pickled for the similarity figure (paper_journal/plots/similarity.py).
# From the repository root, venv active: bash paper_journal/path_modes/run_journal_rise.sh
DEST=paper_journal/path_modes/out_journal
mkdir -p "$DEST"
for exp in exp_004 exp_002 exp_005 exp_003 exp_001 exp_006 exp_007; do echo "$exp"; done | xargs -P 4 -I{} bash -c '
  exp={}; in=paper_journal/benchmark/out/$exp/in
  mkdir -p '"$DEST"'/rise_$exp
  DIVERSE_CONFLICTS=10000 DIVERSE_SAVE='"$DEST"'/rise_$exp timeout 5400 python -u paper_journal/path_modes/diverse.py \
    $in/spec.osc rise0.7 50 $in/rule_injection.lp 2>/dev/null | grep "^{" > '"$DEST"'/rise_$exp.json
  echo "$exp done: $(head -c 200 '"$DEST"'/rise_$exp.json)"
'
echo JOURNAL_RISE_DONE
