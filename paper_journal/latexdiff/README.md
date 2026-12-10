# Diff PDF for the journal version

Two scripts to replace revdiff marks with a latexdiff PDF against the HSCC version.

## The everyday way

Edit in Overleaf as usual, without revdiff marks. For a diff PDF, download the source (Overleaf: Menu,
Download, Source), put the zip in `exports/` and run

```
bash paper_journal/latexdiff/diff_from_zip.sh exports/<download>.zip
```

This writes `exports/<download>_diff.pdf`. The baseline is the HSCC camera-ready source in `docs/paper`
(local only, gitignored, the HSCC Overleaf project is its backup). The rest of this file is what the
script does underneath.

## Switching over, once

1. Freeze the baseline. Take the HSCC camera-ready source and accept its revdiff marks:

   ```
   python accept_revdiff.py HSCC_SRC hscc_baseline
   ```

   Keep `hscc_baseline` untouched from then on (a zip, a tag, or a folder in Overleaf).

2. Accept the marks in the journal source the same way and continue writing without revdiff.
   `\usepackage[clean]{revdiff}` can stay in the preamble, it does nothing without marks.

3. Whenever the coauthors need a diff:

   ```
   bash make_diff.sh hscc_baseline journal_src diff_out
   ```

   This writes `diff_out/diff.pdf`. Old text is red, new text is blue, a bar in the margin marks
   each change.

## What the scripts do

- `accept_revdiff.py` rewrites `\rnew{a}` to `a`, drops `\rold{a}`, rewrites `\rchange{a}{b}` to `b`
  and so on, exactly as `\usepackage[clean]{revdiff}` prints them. Marks inside `%` comments stay. A
  line that only held a dropped mark is removed, so no paragraph break appears.
- `make_diff.sh` flattens both versions with `latexdiff --flatten` and compiles the result.
  Optional arguments: a fourth argument for `--math-markup` (default `fine`), and the environment
  variables `TYPE` for the markup style (default `CCHANGEBAR`) and `MAIN` for the main file name.

## Tested on

The HSCC source in `docs/paper` (22 `\rnew`, 13 `\rold`, 31 `\rchange`, 1 `\rcomment`).

- The accepted source gives the same PDF as `[clean]` except one paragraph. There the original
  had double spaces where a mark sat between two spaces (`$\varphi_2$ \rold{...} is`). The
  accepted text has single spaces, which is the correct output. Putting `{}` in place of each
  dropped mark reproduces the `[clean]` PDF pixel for pixel, so the parser itself is exact.
- A changed inline formula plus added text in Section 4.2 gives a correct diff PDF.

## On Overleaf

`diff.tex` is flattened (all `\input` files inlined), so it can be uploaded on its own into the journal's
Overleaf project, next to `main.tex`. It uses the project's figures and `bibliography.bib`. Compile it by
choosing it as the main document (Menu, Main document), and switch back to `main.tex` afterwards.

## Known limits

- acmart's `acks` and `CCSXML` and the `comment` environment only end at a line that holds nothing but
  `\end{name}`. latexdiff can put its marks on that line, which swallows the rest of the file.
  `make_diff.sh` moves them off (found on the TCPS freeze of 2026-12-10).

- latexdiff treats inline math `$...$` as one word, so a change anywhere in it shows the whole
  old and new formula. Token-level markup (`--math-markup=fine`) applies to display math only.
- The default `UNDERLINE` style strikes out deleted text with ulem, which cannot break a struck
  formula across lines, so it runs into the margin. That is why the default here is
  `CCHANGEBAR` (colour only, deleted text is not struck through).
- Locally the HSCC source only builds after removing the underscores from four bib keys
  (`os2.1_spec`, `beamng_...`). Overleaf does not have this problem.
