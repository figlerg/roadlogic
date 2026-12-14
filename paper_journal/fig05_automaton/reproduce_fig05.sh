#!/usr/bin/env bash
# Fig. 5, the automaton of the running example (automaton.tex), as PDF and PNG.
cd "$(dirname "$0")" || exit 1
pdflatex -interaction=nonstopmode -halt-on-error automaton.tex > /dev/null || { tail -20 automaton.log; exit 1; }
pdftoppm -png -r 250 -singlefile automaton.pdf automaton
rm -f automaton.aux automaton.log
