#!/usr/bin/env bash
# The new Fig. 8 from the saved runs: trace plots, BeamNG stills (frames recorded by shots.sh, which needs
# BeamNG, run it first or with FRESH=1), and fig08.pdf/.png.
#
#     bash paper_journal/fig08_variability/reproduce_fig08.sh
cd "$(dirname "$0")" || exit 1
source ../../venv/bin/activate
if [ "${FRESH:-0}" = 1 ] || [ ! -d beamng_0008/side ]; then bash shots.sh || exit 1; fi
python traces.py || exit 1
python stills.py || exit 1
pdflatex -interaction=nonstopmode -halt-on-error fig08.tex > /dev/null || { tail -20 fig08.log; exit 1; }
pdftoppm -png -r 300 -singlefile fig08.pdf fig08
rm -f fig08.aux fig08.log
