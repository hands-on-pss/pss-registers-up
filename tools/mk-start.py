#!/usr/bin/env python3
"""Make a lab's starting point from its solution.

    tools/mk-start.py labs/04-sequences -o rundir/start/04-sequences

Copies the lab directory to the output directory, and in every text file
replaces each region between a line holding ``EXERCISE-BEGIN`` and the next
line holding ``EXERCISE-END`` (the marker lines included) with a stub:

    // EXERCISE-BEGIN: poll until DONE is set
    ...the solution...
    // EXERCISE-END

becomes

    // TODO: poll until DONE is set

indented like the BEGIN line. The text after ``EXERCISE-BEGIN:`` is the
hint; without one the stub is a plain ``// TODO``. The comment leader is
taken from the BEGIN line (``//`` for PSS and C, ``#`` for YAML and Python).
Markers must pair up and must not nest; anything else is an error and
nothing is written.
"""
import argparse
import os
import re
import shutil
import sys

BEGIN = re.compile(r"^(?P<ind>\s*)(?P<lead>//|#)\s*EXERCISE-BEGIN\b:?\s*(?P<hint>.*?)\s*$")
END = re.compile(r"^\s*(//|#)\s*EXERCISE-END\b")
TEXT_EXT = {".pss", ".c", ".h", ".py", ".yaml", ".yml", ".sv", ".svh"}


class MarkerError(Exception):
    pass


def strip_exercises(text, name="<text>"):
    """Return (text with each exercise region replaced by a stub, regions)."""
    out = []
    open_at = None
    n = 0
    for lineno, line in enumerate(text.splitlines(keepends=True), 1):
        b = BEGIN.match(line)
        if b:
            if open_at is not None:
                raise MarkerError(f"{name}:{lineno}: EXERCISE-BEGIN inside the region "
                                  f"opened at line {open_at}")
            open_at = lineno
            hint = b.group("hint")
            out.append(f"{b.group('ind')}{b.group('lead')} TODO{': ' + hint if hint else ''}\n")
            continue
        if END.match(line):
            if open_at is None:
                raise MarkerError(f"{name}:{lineno}: EXERCISE-END without EXERCISE-BEGIN")
            open_at = None
            n += 1
            continue
        if open_at is None:
            out.append(line)
    if open_at is not None:
        raise MarkerError(f"{name}:{open_at}: EXERCISE-BEGIN is never closed")
    return "".join(out), n


def make_start(src, dst):
    """Copy lab directory src to dst with exercises stubbed; return region count."""
    staged = {}
    total = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
        for f in sorted(files):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, src)
            if os.path.splitext(f)[1] in TEXT_EXT:
                with open(p) as fp:
                    text, n = strip_exercises(fp.read(), rel)
                staged[rel] = text
                total += n
            else:
                staged[rel] = None
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    for rel, text in staged.items():
        q = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        if text is None:
            shutil.copyfile(os.path.join(src, rel), q)
        else:
            with open(q, "w") as fp:
                fp.write(text)
    return total


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lab", help="lab directory (the solution), e.g. labs/04-sequences")
    ap.add_argument("-o", "--out", required=True, help="where to write the starting point")
    a = ap.parse_args(argv)
    try:
        n = make_start(a.lab, a.out)
    except MarkerError as e:
        print(f"mk-start: {e}", file=sys.stderr)
        return 1
    print(f"mk-start: {a.out}: {n} exercise region(s) stubbed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
