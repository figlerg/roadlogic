#!/usr/bin/env bash
# The diff PDF of an Overleaf download against the HSCC camera-ready version, in one step.
#
#     bash paper_journal/latexdiff/diff_from_zip.sh exports/<overleaf download>.zip
#
# Writes <zip without .zip>_diff.pdf next to the zip, <zip without .zip>_new.pdf with the deleted text hidden, plus a folder <zip without .zip>_diff/ with diff.tex
# (flattened, compiles on Overleaf as well) and the build logs. The baseline is docs/paper with its revdiff
# marks accepted. Revdiff marks left in the download are accepted too. Bib keys with underscores, which
# only break the local build, are renamed in the build folder only.
ZIP=${1:?the Overleaf source zip}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
BASE=$ROOT/docs/paper
OUT=$(cd "$(dirname "$ZIP")" && pwd)/$(basename "${ZIP%.zip}")_diff
[ -d "$BASE" ] || { echo "no HSCC baseline at $BASE"; exit 1; }
[ -e "$OUT" ] && { echo "$OUT exists, remove it or rename the zip"; exit 1; }
WORK=$(mktemp -d)

unzip -q "$ZIP" -d "$WORK/download" || exit 1
python3 "$HERE/accept_revdiff.py" "$BASE" "$WORK/old" > /dev/null || exit 1
python3 "$HERE/accept_revdiff.py" "$WORK/download" "$WORK/new" > /dev/null || exit 1

# latexdiff and the first compile (fails locally on underscore bib keys, which is fixed below)
bash "$HERE/make_diff.sh" "$WORK/old" "$WORK/new" "$OUT" > /dev/null 2>&1
[ -f "$OUT/diff.tex" ] || { echo "latexdiff failed, see $OUT/latexdiff.log"; exit 1; }
cp "$OUT/diff.tex" "$OUT/diff_for_overleaf.tex"

cd "$OUT" || exit 1
for key in $(grep -oE '^@[a-zA-Z]+\{[^,]*_[^,]*,' bibliography.bib | sed -E 's/^@[a-zA-Z]+\{//; s/,$//'); do
    sed -i "s/\b$key\b/${key//_/}/g" bibliography.bib diff.tex
done
rm -f diff.aux diff.bbl
latexmk -pdf -interaction=nonstopmode -halt-on-error diff.tex > diff_build.log 2>&1 \
    || { echo "compile failed, see $OUT/diff_build.log"; grep -m3 -A3 '^!' diff.log; exit 1; }
cp diff.pdf "$OUT.pdf"
echo "wrote $OUT.pdf ($(pdfinfo diff.pdf | awk '/^Pages/ {print $2}') pages)"

# The same diff with the deleted text hidden, easier to read. A change bar still marks where text was removed.
NEWONLY=${OUT%_diff}_new
sed -E 's/^\\providecommand\{\\DIFdeltex\}\[1\]\{.*\} %DIF PREAMBLE$/\\providecommand{\\DIFdeltex}[1]{\\protect\\cbdelete} %DIF PREAMBLE/' \
    diff.tex > diff_new.tex
grep -q 'DIFdeltex}\[1\]{\\protect\\cbdelete}' diff_new.tex || { echo "could not hide deletions in diff_new.tex"; exit 1; }
latexmk -pdf -interaction=nonstopmode -halt-on-error diff_new.tex > diff_new_build.log 2>&1 \
    || { echo "compile failed, see $OUT/diff_new_build.log"; grep -m3 -A3 '^!' diff_new.log; exit 1; }
cp diff_new.pdf "$NEWONLY.pdf"
echo "wrote $NEWONLY.pdf ($(pdfinfo diff_new.pdf | awk '/^Pages/ {print $2}') pages)"
