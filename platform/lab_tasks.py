"""dv-flow tasks of the lab archetype (platform/flow.yaml).

  LabCov    the coverage of a traced lab.Case: `pssc cov from-trace` of its
            run, merged with the seeds run before, then `cov report` and
            `cov gaps` (lab.Cov in platform/flow.yaml).
  LabStart  a lab's starting point: tools/mk-start.py of the lab directory
            (`lab`) into the task's rundir (`start/`), and the pssSource
            fileset of its PSS (`include`, globs under `pss/`, as the lab's
            own `pss-src` names them). A lab feeds it to lab.Image, so
            `dfm run labs-start` proves every starting point still builds.
  LabCRun   a lab's scenario as C (lab.CRun): `pssc compile -t <target>` of
            the pssSource inputs, built with gcc against the wb_dma host model
            (platform/c), and run. c-embedded first compiles the generated C
            -ffreestanding and lists what it needs from the platform (needs.txt).

LabCov and LabCRun keep the commands they ran in their rundir as commands.sh
(platform/cmdlog.py) and print each pssc command as it runs.
"""
import glob
import importlib.util
import os

_MK_START = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "..", "tools", "mk-start.py")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _mk_start():
    return _load("mk_start", _MK_START)


cmdlog = _load("cmdlog", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "cmdlog.py"))


async def LabStart(ctxt, input):
    from dv_flow.mgr import FileSet, TaskDataResult
    mk = _mk_start()
    lab = input.params.lab
    out = os.path.join(input.rundir, "start")
    try:
        n = mk.make_start(lab, out)
    except mk.MarkerError as e:
        print("lab_tasks: mk-start %s: %s" % (lab, e))
        return TaskDataResult(status=1, changed=True)
    print("lab_tasks: %s: %d exercise region(s) stubbed" % (out, n))
    base = os.path.join(out, "pss")
    files = []
    for pat in input.params.include:
        files += sorted(os.path.relpath(f, base)
                        for f in glob.glob(os.path.join(base, pat), recursive=True))
    return TaskDataResult(status=0, changed=True, output=[
        FileSet(src=input.name, filetype="pssSource", basedir=base,
                files=files)])


async def _pssc(argv, rundir, log, header=True, check=True):
    import asyncio
    import sys
    py = os.environ.get("PYHDL_IF_PYTHON") or sys.executable
    env = dict(os.environ, PSSC_NO_DAEMON="1")
    cmdlog.show("lab_tasks", cmdlog.add(["pssc", *argv], rundir,
                                        out=None if header else log,
                                        check=check))
    with open(os.path.join(rundir, log), "a") as logf:
        if header:
            logf.write("$ pssc %s\n" % " ".join(argv))
            logf.flush()
        proc = await asyncio.create_subprocess_exec(
            py, "-m", "pssc", *argv, cwd=rundir, env=env, stdout=logf,
            stderr=asyncio.subprocess.STDOUT)
        rc = await proc.wait()
    if rc != 0:
        print("lab_tasks: `pssc %s` failed; see %s"
              % (" ".join(argv[:2]), os.path.join(rundir, log)))
    return rc


async def LabCov(ctxt, input):
    """The coverage of a traced lab.Case (platform/flow.yaml: lab.Cov).

    The case's run directory is the sibling `<lab>.cases.<case>_<i>` of this
    task's (`<lab>.<task>`); its trace is the newest file in `traces/`. Each seed's report
    (seed<N>.json, .cdb) stays in the rundir, so running the case and this
    task again with `-D seed=M` adds a seed to the merged report.
    """
    from dv_flow.mgr import TaskDataResult
    rundir = input.rundir
    os.makedirs(rundir, exist_ok=True)
    imgs = [os.path.join(fs.basedir, f) for fs in input.inputs
            if getattr(fs, "filetype", None) == "zuspecImage" for f in fs.files]
    top = os.path.dirname(rundir)
    lab = os.path.basename(rundir).rsplit(".", 1)[0]
    cases = sorted(glob.glob(os.path.join(
        top, "%s.cases.%s_*" % (lab, input.params.case))))
    traces = os.path.join(cases[0], "traces") if cases else ""
    if not imgs or not os.path.isdir(traces):
        print("lab_tasks: no image or no trace (%s); run the case first"
              % (traces or "%s.cases.%s" % (lab, input.params.case)))
        return TaskDataResult(status=1, changed=True)
    # The newest trace only: a run of the other engine leaves its own (.ndjson
    # from pyvm, .pstrace from the C engine) in the same directory.
    files = sorted((os.path.join(traces, f) for f in os.listdir(traces)),
                   key=os.path.getmtime)
    if not files:
        print("lab_tasks: %s is empty; run the case first" % traces)
        return TaskDataResult(status=1, changed=True)
    trace = files[-1]
    seed = input.params.seed_n
    log = "pssc_cov.log"
    open(os.path.join(rundir, log), "w").close()
    cmdlog.start(rundir)
    for ext in ("json", "cdb"):
        out = "seed%s.%s" % (seed, ext)
        if await _pssc(["cov", "from-trace", trace, "--image", imgs[0],
                        "-o", out], rundir, log) != 0:
            return TaskDataResult(status=1, changed=True)
        runs = sorted(glob.glob(os.path.join(rundir, "seed*." + ext)))
        if await _pssc(["cov", "merge", *runs, "-o", "all." + ext],
                       rundir, log) != 0:
            return TaskDataResult(status=1, changed=True)
    open(os.path.join(rundir, "report.txt"), "w").close()
    if await _pssc(["cov", "report", "all.json"], rundir, "report.txt",
                   header=False) != 0:
        return TaskDataResult(status=1, changed=True)
    open(os.path.join(rundir, "gaps.txt"), "w").close()
    await _pssc(["cov", "gaps", "all.cdb", "--kind", "cgbin"], rundir,
                "gaps.txt", header=False, check=False)
    seeds = sorted(os.path.basename(f)[4:-5]
                   for f in glob.glob(os.path.join(rundir, "seed*.json")))
    print("lab_tasks: coverage of seeds %s in %s (report.txt, gaps.txt)"
          % (", ".join(seeds), rundir))
    return TaskDataResult(status=0, changed=True)


_C_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "c")


def _sh(argv, rundir, log):
    import subprocess
    cmdlog.add(argv, rundir)
    with open(os.path.join(rundir, log), "a") as logf:
        logf.write("$ %s\n" % " ".join(argv))
        logf.flush()
        return subprocess.run(argv, cwd=rundir, stdout=logf,
                              stderr=subprocess.STDOUT).returncode


async def LabCRun(ctxt, input):
    """A lab's scenario as a C program (platform/flow.yaml: lab.CRun).

    rundir: gen/ (the generated C), obj/, run (the program), gen.log,
    cc.log, run.log (its output, with each register access as BUS W/R) and,
    for c-embedded, needs.txt (`nm -u` of the -ffreestanding objects: the
    symbols the platform supplies). The run's seed is the root `seed`.
    """
    import shutil
    from dv_flow.mgr import TaskDataResult
    p = input.params
    tgt, rundir = p.target, input.rundir
    fail = lambda what: (print("lab_tasks: %s %s failed; see %s"
                               % (tgt, what, rundir)),
                         TaskDataResult(status=1, changed=True))[1]
    for d in ("gen", "obj"):
        shutil.rmtree(os.path.join(rundir, d), ignore_errors=True)
        os.makedirs(os.path.join(rundir, d))
    for f in ("gen.log", "cc.log", "run.log", "needs.txt"):
        if os.path.exists(os.path.join(rundir, f)):
            os.remove(os.path.join(rundir, f))
    cmdlog.start(rundir)
    srcs = []
    for fs in input.inputs:
        if getattr(fs, "filetype", None) == "pssSource":
            srcs += [f if os.path.isabs(f) else os.path.join(fs.basedir, f)
                     for f in fs.files]
    if await _pssc(["compile", "-t", tgt, "--root-action", p.root, "-o",
                    "gen", *srcs], rundir, "gen.log") != 0:
        return fail("pssc compile")
    import dv_solve
    import zuspec.be.sw as besw
    share = os.path.join(os.path.dirname(besw.__file__), "share")
    gen = sorted(glob.glob(os.path.join(rundir, "gen", "*.c")))
    plat = [os.path.join(_C_DIR, "dma_bus.c")]
    if tgt.startswith("c-embedded"):
        # The generated C needs no libc: compile it freestanding and list
        # what it leaves undefined, less the runtime (zsp_*) and itself.
        free = []
        for c in gen:
            o = os.path.join(rundir, "obj", "free_" + os.path.basename(c)[:-2] + ".o")
            if _sh(["gcc", "-std=c99", "-Wall", "-Wno-unused-but-set-variable",
                    "-Werror", "-ffreestanding", "-fno-pic", "-I" + share + "/include",
                    "-Igen", "-c", c, "-o", o], rundir, "cc.log") != 0:
                return fail("-ffreestanding compile")
            free.append(o)
        import subprocess
        nm = lambda *a: subprocess.run(["nm", *a, *free], capture_output=True,
                                       text=True).stdout.split("\n")
        defined = {l.split()[2] for l in nm("--defined-only") if len(l.split()) == 3}
        needs = sorted({l.split()[1] for l in nm("-u") if len(l.split()) == 2}
                       - defined)
        needs = [n for n in needs if not n.startswith(("zsp_", "_GLOBAL_OFFSET"))]
        with open(os.path.join(rundir, "needs.txt"), "w") as fp:
            fp.write("\n".join(needs) + "\n")
        for o in free:
            os.remove(o)
        plat.append(os.path.join(_C_DIR, "embedded_main.c"))
    # pssc_solve.c (runtime solving) takes dv-solve's headers, the rest
    # be-sw's: the two carry conflicting zsp_alloc.h files.
    objs = []
    for c in gen + sorted(glob.glob(os.path.join(share, "rt", "*.c"))) + plat:
        inc = (["-I" + d for d in dv_solve.get_incdirs()]
               if os.path.basename(c) == "pssc_solve.c" else ["-I" + share + "/include"])
        o = os.path.join(rundir, "obj", os.path.basename(c)[:-2] + ".o")
        if _sh(["gcc", "-c", "-w", "-g", *inc, "-Igen", c, "-o", o],
               rundir, "cc.log") != 0:
            return fail("gcc")
        objs.append(o)
    lib = dv_solve.get_libdirs()[0]
    if _sh(["gcc", "-o", "run", *objs, "-L" + lib, "-ldv_solve",
            "-Wl,-rpath," + lib], rundir, "cc.log") != 0:
        return fail("link")
    import subprocess
    cmdlog.add(["./run", str(p.seed_n)], rundir, out="run.log")
    with open(os.path.join(rundir, "run.log"), "w") as fp:
        rc = subprocess.run([os.path.join(rundir, "run"), str(p.seed_n)],
                            cwd=rundir, stdout=fp, stderr=subprocess.STDOUT,
                            timeout=60).returncode
    if rc != 0:
        return fail("run (exit %d)" % rc)
    print("lab_tasks: %s ran (%s/run.log)%s" % (
        tgt, rundir, "; needs " + " ".join(needs) if tgt.startswith("c-embedded") else ""))
    return TaskDataResult(status=0, changed=True)
