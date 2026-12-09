"""Accept all revdiff marks in LaTeX sources, as revdiff's [clean] option prints them.

Usage: python accept_revdiff.py SRC_DIR OUT_DIR

Copies SRC_DIR to OUT_DIR and rewrites every .tex file in OUT_DIR so that
\\rnew{a} becomes a, \\rold{a} disappears, \\rchange{a}{b} becomes b, and so on
(the table CLEAN below). The PDF of OUT_DIR should match SRC_DIR compiled with
\\usepackage[clean]{revdiff}. Marks inside % comments are left alone.
"""
import os
import re
import shutil
import sys

# macro name: (number of arguments, index of the kept argument or None)
CLEAN = {
    "rnew": (1, 0),
    "rold": (1, None),
    "rchange": (2, 1),
    "rtag": (1, None),
    "rcomment": (1, None),
    "renclose": (2, 1),
    "rtchange": (3, 2),
    "rtcomment": (2, None),
    "rtenclose": (3, 2),
    "rlegend": (0, None),
}
MACRO = re.compile(r"\\(" + "|".join(sorted(CLEAN, key=len, reverse=True)) + r")(?![A-Za-z])")


def in_comment(text, pos):
    """True if pos is after an unescaped % on its line."""
    line_start = text.rfind("\n", 0, pos) + 1
    i = line_start
    while i < pos:
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "%":
            return True
        i += 1
    return False


def read_group(text, pos):
    """Read a {...} group starting at or after whitespace from pos. Return (content, end)."""
    while pos < len(text) and text[pos] in " \t\n":
        pos += 1
    if pos >= len(text) or text[pos] != "{":
        raise ValueError(f"expected '{{' at offset {pos}: {text[pos:pos + 40]!r}")
    depth, i = 0, pos
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "%":
            i = text.find("\n", i)
            if i < 0:
                break
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[pos + 1:i], i + 1
        i += 1
    raise ValueError(f"unbalanced braces from offset {pos}")


def drop_if_line_empty(text, start, end):
    """Widen [start, end) to the whole line if only whitespace is left on it."""
    ls = text.rfind("\n", 0, start) + 1
    le = text.find("\n", end)
    le = len(text) if le < 0 else le
    if text[ls:start].strip() == "" and text[end:le].strip() == "":
        return ls, min(le + 1, len(text))
    return start, end


def accept(text):
    """Return text with all revdiff marks accepted."""
    out, pos = [], 0
    while True:
        m = MACRO.search(text, pos)
        if m is None:
            out.append(text[pos:])
            return "".join(out)
        if in_comment(text, m.start()):
            out.append(text[pos:m.end()])
            pos = m.end()
            continue
        nargs, keep = CLEAN[m.group(1)]
        args, end = [], m.end()
        for _ in range(nargs):
            arg, end = read_group(text, end)
            args.append(arg)
        if keep is None:
            start, end = drop_if_line_empty(text, m.start(), end)
            out.append(text[pos:start])
        else:
            out.append(text[pos:m.start()])
            out.append(accept(args[keep]))
        pos = end


def accept_dir(src, dst):
    """Copy src to dst and accept the marks in every .tex file. Return the changed files."""
    shutil.copytree(src, dst)
    changed = []
    for root, _, files in os.walk(dst):
        for f in files:
            if not f.endswith(".tex"):
                continue
            p = os.path.join(root, f)
            with open(p, encoding="utf-8") as fh:
                old = fh.read()
            new = accept(old)
            if new != old:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(new)
                changed.append(os.path.relpath(p, dst))
    return changed


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if os.path.exists(sys.argv[2]):
        sys.exit(f"{sys.argv[2]} exists, choose a new directory")
    for f in accept_dir(sys.argv[1], sys.argv[2]):
        print("accepted marks in", f)
