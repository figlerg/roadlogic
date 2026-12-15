#!/usr/bin/env bash
# Build a latexdiff PDF of two versions of a paper.
#
# Usage: make_diff.sh OLD_DIR NEW_DIR OUT_DIR [MATH_MARKUP]
#
# OLD_DIR and NEW_DIR each hold a main.tex. NEW_DIR is copied to OUT_DIR, so
# figures and the bibliography come from the new version. The diff is written
# to OUT_DIR/diff.tex and compiled to OUT_DIR/diff.pdf. MATH_MARKUP is passed to
# latexdiff --math-markup (fine by default, use coarse or whole if fine breaks
# a formula). Accept revdiff marks first with accept_revdiff.py, latexdiff does
# not know them.

OLD=${1:?old dir}
NEW=${2:?new dir}
OUT=${3:?out dir}
MATH=${4:-fine}
TYPE=${TYPE:-CCHANGEBAR}
MAIN=${MAIN:-main.tex}

[ -e "$OUT" ] && { echo "$OUT exists, choose a new directory"; exit 1; }
cp -r "$NEW" "$OUT" || exit 1
OLD=$(cd "$OLD" && pwd)
cd "$OUT" || exit 1

# aspbox is the paper's ASP listing (\lstnewenvironment): diffed as a whole block like lstlisting, since
# latexdiff marks inside an unknown environment and its marks break the listing's @...@ escapes. A tabular
# or tikzpicture is marked as one block (PICTUREENV): marks inside \cmidrule(lr){3-5} or TikZ coordinates broke the build
latexdiff --flatten --encoding=utf8 --math-markup="$MATH" --type="$TYPE" \
    --config="VERBATIMLINEENV=lstlisting;verbatim[*]?;aspbox,PICTUREENV=(?:picture|DIFnomarkup|tabular|tikzpicture)[\w\d*@]*" \
    "$OLD/$MAIN" "$MAIN" > diff.tex 2> latexdiff.log \
    || { echo "latexdiff failed, see $OUT/latexdiff.log"; exit 1; }
# Environments of the comment package (comment, and acmart's CCSXML and acks) only end at a line that holds
# nothing but \end{name}. latexdiff appends "%DIF >" to such lines in added text, which swallows the rest of
# the file. The mark is dropped from every line that only begins or ends an environment.
sed -i -E 's/^[[:space:]]*(\\(begin|end)\{[A-Za-z*]+\})[[:space:]]*%DIF.*$/\1/' diff.tex
# latexdiff can also put text in front of such an \end (its own closing brace), so it goes on a line of its own.
sed -i -E 's/^(.*[^[:space:]].*)(\\end\{(comment|CCSXML|acks)\})[[:space:]]*$/\1\n\2/' diff.tex
latexmk -pdf -interaction=nonstopmode -halt-on-error diff.tex > diff_build.log 2>&1 \
    || { echo "compile failed, see $OUT/diff_build.log"; grep -m3 -A3 '^!' diff_build.log; exit 1; }
echo "wrote $OUT/diff.pdf"
