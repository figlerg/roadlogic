#!/usr/bin/env bash
# Render the meeting documents to PDF: paper_journal/pdf/<name>.pdf
#
#     bash paper_journal/render_docs.sh
#
# Needs pandoc and xelatex. Links between the rendered documents point to their PDFs, other relative
# links back into the repository. Images come from the paths in the markdown.
HERE=$(cd "$(dirname "$0")" && pwd)
DOCS="RESULTS SELECTED_EXAMPLES BENCHMARK_FRAMING RESULTS_detailed"
export RENDERED="$DOCS"
cd "$HERE" || exit 1
for d in $DOCS; do
    pandoc "$d.md" -o "pdf/$d.pdf" --pdf-engine=xelatex --resource-path="$HERE" \
        --lua-filter=pdf/links.lua -V geometry:margin=2cm -V fontsize=10pt -V colorlinks=true \
        -V linkcolor=blue -V urlcolor=blue -V mainfont="DejaVu Serif" -V monofont="DejaVu Sans Mono" \
        || { echo "failed: $d"; exit 1; }
    echo "wrote pdf/$d.pdf"
done
