"""The commands a task runs, in plain view (lab_tasks.py, uvm/pssvm_tasks.py).

Each task that runs pssc (or gcc) writes the commands to `commands.sh` in its
rundir, as a script that reruns them outside dv-flow: it cds to the rundir,
and paths inside the checkout are relative to it. `show` prints a command to
the dfm log as it runs.
"""
import os
import shlex

_HEAD = ("#!/bin/sh\n"
         "# The commands this task ran; rerun them with `sh commands.sh`\n"
         "# (pssc and gcc from the checkout's environment: `direnv exec`).\n"
         "set -e\n"
         "cd \"$(dirname \"$0\")\"\n")

_PREFIXES = ("-Wl,-rpath,", "-I", "-L")


def _top(rundir):
    """The checkout: the nearest directory above rundir holding packages/."""
    d = os.path.abspath(rundir)
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        if os.path.isdir(os.path.join(d, "packages")):
            return d
    return None


def _rel(arg, rundir, top):
    for pre in ("",) + _PREFIXES:
        if arg.startswith(pre) and os.path.isabs(arg[len(pre):]):
            path = arg[len(pre):]
            if top and (path + os.sep).startswith(top + os.sep):
                return pre + os.path.relpath(path, rundir)
            return arg
    return arg


def line(argv, rundir):
    """argv (`py -m pssc` shown as `pssc`) as one shell line, relative paths."""
    if len(argv) > 2 and argv[1:3] == ["-m", "pssc"]:
        argv = ["pssc"] + list(argv[3:])
    top = _top(rundir)
    return shlex.join(_rel(a, rundir, top) for a in argv)


def start(rundir):
    """Begin a fresh commands.sh in rundir."""
    with open(os.path.join(rundir, "commands.sh"), "w") as fp:
        fp.write(_HEAD)


def add(argv, rundir, out=None, check=True):
    """Append argv to rundir/commands.sh (`> out` if its output goes to a
    file; `|| true` if the task does not stop when it fails)."""
    text = (line(argv, rundir) + (" > " + shlex.quote(out) if out else "")
            + ("" if check else " || true"))
    with open(os.path.join(rundir, "commands.sh"), "a") as fp:
        fp.write(text + "\n")
    return text


def show(task, text):
    print("%s: $ %s" % (task, text), flush=True)
