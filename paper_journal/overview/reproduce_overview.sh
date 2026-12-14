#!/usr/bin/env bash
# The method overview: overview.pdf (as the original) and overview_beamng.pdf (with the BeamNG frame), PNGs
# at the original's resolution for viewing, and compare.png, the redraw over the original.
#
#     bash paper_journal/overview/reproduce_overview.sh
cd "$(dirname "$0")" || exit 1
source ../../venv/bin/activate
python assets.py || exit 1
pdflatex -interaction=nonstopmode -halt-on-error overview.tex > /dev/null || { tail -30 overview.log; exit 1; }
pdflatex -interaction=nonstopmode -halt-on-error -jobname=overview_beamng '\def\withbeamng{}\input{overview.tex}' > /dev/null \
    || { tail -30 overview_beamng.log; exit 1; }
for f in overview overview_beamng; do
    pdftoppm -png -r 774 -singlefile "$f.pdf" "$f"    # 395.8225pt at 774 dpi is the original's 4263 px
done
python compare.py
rm -f ./*.aux ./*.log
