#!/usr/bin/env python3
"""Write the generated part of each lab's "Under the hood" section.

    tools/under-the-hood.py [--rundir DIR] [--check] [docs/labs/NN-x/hands-on.md ...]

Each pssc task writes the commands it ran to ``commands.sh`` in its rundir
(platform/cmdlog.py). This script takes a lab's ``labNN.img`` commands (and,
for lab 12, ``lab12.cov``) from the lab's own rundir (``labs/NN-x/rundir``,
or --rundir), rewrites the paths relative to the lab's folder, and puts
them at the top of the hands-on page's ``## Under the hood`` section: the
heading, one sentence and the command block(s). The page's own text after
the last block is kept. A page without the section gets it just before
``## What to observe``. Run the lab first from its folder, e.g.
``cd labs/01-hello && dfm run img -f -u log``. With ``--check`` nothing is
written; the exit status is 1 if a page is out of date.
"""
import argparse
import os
import re
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = "## Under the hood"
NEXT = "## What to observe"


def read_commands(path):
    """The command lines of a commands.sh (no shebang, comments, set, cd)."""
    lines = []
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or line.startswith("set ") \
                    or line.startswith("cd "):
                continue
            lines.append(line)
    return lines


def lab_paths(line, task):
    """Paths in a command, run in rundir/<task>, made relative to the lab."""
    def fix(word):
        if word.startswith("../") or (
                "/" not in word and word.endswith((".zbc", ".json", ".cdb", ".txt"))):
            return os.path.normpath(os.path.join("rundir", task, word))
        return word
    return " ".join(fix(w) for w in line.split(" "))


def wrap(line, width=72):
    """Fill words into lines of at most `width`, with shell continuations."""
    words = []
    for w in line.split(" "):
        # Keep an option and its value on one line.
        if words and words[-1].startswith("-") and " " not in words[-1] \
                and not w.startswith(("-", ">", "|")):
            words[-1] += " " + w
        else:
            words.append(w)
    out, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            out.append(cur)
            cur = w
        else:
            cur = cur + " " + w if cur else w
    out.append(cur)
    return " \\\n    ".join(out)


def para(text):
    return textwrap.fill(text, 76, break_on_hyphens=False, break_long_words=False)


def section(lab, rundir):
    """The generated part: heading, sentence, command block(s)."""
    img = "lab%s.img" % lab
    lines = [HEAD, "", para(
        "The lab's image is one `pssc build`, which dfm runs in "
        "`rundir/%s/`. From the lab's folder:" % img), "", "```sh"]
    for c in read_commands(os.path.join(rundir, img, "commands.sh")):
        lines.append(wrap(lab_paths(c, img)))
    lines += ["```"]
    if lab == "12":
        cov = "lab12.cov"
        lines += ["", para(
            "`dfm run cov` then turns the case's trace into coverage "
            "(in `rundir/%s/`):" % cov), "", "```sh"]
        for c in read_commands(os.path.join(rundir, cov, "commands.sh")):
            lines.append(wrap(lab_paths(c, cov)))
        lines += ["```"]
    return "\n".join(lines) + "\n"


def update(page, rundir=None):
    folder = os.path.basename(os.path.dirname(os.path.abspath(page)))
    lab = folder[:2]
    rundir = rundir or os.path.join(ROOT, "labs", folder, "rundir")
    with open(page) as f:
        text = f.read()
    new = section(lab, rundir)
    start = text.find(HEAD + "\n")
    if start >= 0:
        # Replace through the closing fence of the last generated block.
        end = start
        for _ in range(new.count("```sh")):
            end = text.index("\n```\n", text.index("```sh", end)) + len("\n```\n")
        return text, text[:start] + new + text[end:]
    at = text.find(NEXT)
    if at < 0:
        raise SystemExit("%s: no '%s' heading" % (page, NEXT))
    return text, text[:at] + new + "\n" + text[at:]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pages", nargs="*")
    ap.add_argument("--rundir", help="default: labs/NN-x/rundir per page")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    labs = os.path.join(ROOT, "docs", "labs")
    pages = args.pages or sorted(
        os.path.join(labs, d, "hands-on.md") for d in os.listdir(labs)
        if re.match(r"\d\d-", d)
        and os.path.exists(os.path.join(labs, d, "hands-on.md"))
        and HEAD in open(os.path.join(labs, d, "hands-on.md")).read())
    stale = 0
    for page in pages:
        old, new = update(page, args.rundir)
        if old == new:
            continue
        stale += 1
        if args.check:
            print("%s: out of date" % page)
        else:
            with open(page, "w") as f:
                f.write(new)
            print("%s: updated" % page)
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
