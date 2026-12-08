"""dv-flow tasks for running the PSS model in the bench: on pssc's C engine
over DPI-C (`engine: c`, the default) or its Python VM, pyvm (`engine: py`).

Each task runs pssc with `$PYHDL_IF_PYTHON` when set (for pyvm, the
interpreter the simulation will embed), else the Python dfm itself runs on
(the project's, which ivpm gives pssc and pyhdl-if). Nothing here names a
tree. Each pssc run is printed and kept in the task's
rundir as commands.sh (platform/cmdlog.py), to rerun outside dv-flow.

  PssvmRuntime  the SV runtime the bench compiles. With `engine: c`, the C
                variant of zsp_rt_bc_pkg.sv, pssvm_pkg.sv, pssc_reg_pkg.sv
                and the C engine's library. With `engine: py`, pyhdl_if.sv,
                the pyvm variant and the pyhdl-if library the image links;
                and, for the run, pssc's shim (pssvm_dpi_shim) on PYTHONPATH.
  PssvmImage    `pssc build` of the pssSource inputs into a .zbc image, and
                the `+pssvm.img=` plusarg that points the run at it.
  PssvmSvApi    `pssc sv-api` of the platform's image: the typed package
                (`<root>_rt_pkg`) the bench compiles. Its import API is the
                imports the platform declares, so every lab image built on
                the platform loads into the same bench build.
"""
import asyncio
import hashlib
import importlib.util
import os
import sys

_spec = importlib.util.spec_from_file_location("cmdlog", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "cmdlog.py"))
cmdlog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmdlog)


def _python():
    return os.environ.get("PYHDL_IF_PYTHON") or sys.executable


async def _query(py, *argv):
    """stdout of `py argv...` (one line), or None."""
    env = dict(os.environ, PSSC_NO_DAEMON="1")
    proc = await asyncio.create_subprocess_exec(
        py, *argv, env=env, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT)
    out, _ = await proc.communicate()
    text = out.decode().strip()
    if proc.returncode != 0:
        print("pssvm_tasks: `%s %s` failed:\n%s" % (py, " ".join(argv), text))
        return None
    return text


def _param(input, name, default):
    v = getattr(input.params, name, None)
    return default if v in (None, "", []) else v


async def PssvmRuntime(ctxt, input):
    """`engine` py: pyvm over pyhdl-if; c: the C engine's runtime variant and
    library (`pssc sv-pssvm-path --rt-bc c`, `--lib`), no Python in the run."""
    from dv_flow.mgr import FileSet, TaskDataResult
    py = _python()
    engine = _param(input, "engine", "py")
    if engine not in ("py", "c"):
        print("pssvm_tasks: engine must be py or c, not %r" % engine)
        return TaskDataResult(status=1)
    rt = await _query(py, "-m", "pssc", "sv-pssvm-path", "--rt-bc", engine)
    rt_inc = await _query(py, "-m", "pssc", "sv-pssvm-path", "--rt-bc-incdir")
    pkg = await _query(py, "-m", "pssc", "sv-pssvm-path", "--file")
    reg = await _query(py, "-m", "pssc", "sv-core-path", "--file")
    if engine == "c":
        lib = await _query(py, "-m", "pssc", "sv-pssvm-path", "--lib")
        shim = hdl = ""
    else:
        lib = ""
        shim = await _query(py, "-m", "pssc", "sv-pssvm-path", "--py")
        hdl = await _query(py, "-c", "import hdl_if, os; "
                           "print(os.path.join(hdl_if.share(), 'dpi')); "
                           "print(hdl_if.get_entry())")
    if None in (rt, rt_inc, pkg, reg, lib, shim, hdl):
        return TaskDataResult(status=1)
    if engine == "c":
        lib = lib.splitlines()[-1]
        out = [ctxt.mkDataItem("hdlsim.SimElabArgs", dpilibs=[lib])]
    else:
        hdl_share, hdl_lib = hdl.splitlines()[-2:]
        out = [FileSet(src=input.name, filetype="systemVerilogSource",
                       basedir=hdl_share, files=["pyhdl_if.sv"],
                       incdirs=[hdl_share], defines=["HAVE_PYHDL_IF"]),
               ctxt.mkDataItem("hdlsim.SimElabArgs", dpilibs=[hdl_lib])]
    # compile order: pyhdl-if (py), the runtime, then pssvm_pkg (imports the
    # runtime); pssc_reg_pkg stands alone, and a generated package imports all
    out += [
        FileSet(src=input.name, filetype="systemVerilogSource",
                basedir=os.path.dirname(rt), files=[os.path.basename(rt)],
                incdirs=[rt_inc]),
        FileSet(src=input.name, filetype="systemVerilogSource",
                basedir=os.path.dirname(pkg), files=[os.path.basename(pkg)]),
        FileSet(src=input.name, filetype="systemVerilogSource",
                basedir=os.path.dirname(reg), files=[os.path.basename(reg)]),
    ]
    # py: the simulation imports pssc's shim (pssvm_dpi_shim); the image
    # forwards std.Env to the run, so the user's PYTHONPATH needn't carry it
    if engine == "py":
        env = ctxt.mkDataItem("std.Env")
        env.prepend_path = {"PYTHONPATH": shim}
        out.append(env)
    return TaskDataResult(status=0, changed=input.changed, output=out)


def _pss_sources(input):
    srcs = []
    for fs in input.inputs:
        if getattr(fs, "filetype", None) != "pssSource":
            continue
        srcs += [f if os.path.isabs(f) else os.path.join(fs.basedir, f)
                 for f in fs.files]
    return srcs


async def _run(py, argv, rundir, log):
    cmdlog.show("pssvm_tasks", cmdlog.line([py, *argv], rundir))
    env = dict(os.environ, PSSC_NO_DAEMON="1")
    with open(os.path.join(rundir, log), "w") as logf:
        proc = await asyncio.create_subprocess_exec(
            py, *argv, cwd=rundir, env=env, stdout=logf,
            stderr=asyncio.subprocess.STDOUT)
        rc = await proc.wait()
    if rc != 0:
        print("pssvm_tasks: `pssc %s` failed; see %s"
              % (argv[2], os.path.join(rundir, log)))
    return rc


def _sig(py, argv, srcs):
    h = hashlib.md5((py + " ".join(argv)).encode())
    for f in srcs:
        with open(f, "rb") as fp:
            h.update(fp.read())
    return h.hexdigest()


async def PssvmImage(ctxt, input):
    from dv_flow.mgr import FileSet, TaskDataResult
    py = _python()
    rundir = input.rundir
    os.makedirs(rundir, exist_ok=True)
    root = _param(input, "root", "pss_top")
    img = os.path.join(rundir, root + ".zbc")
    srcs = _pss_sources(input)
    argv = ["-m", "pssc", "build", *srcs, "--root", root, "--api",
            "--image", img]
    for spec in _param(input, "exports", [root + "::*"]):
        argv += ["--export-action", spec]

    out = [ctxt.mkDataItem("hdlsim.SimRunArgs", plusargs=["pssvm.img=" + img]),
           FileSet(src=input.name, filetype="zuspecImage", basedir=rundir,
                   files=[os.path.basename(img)])]
    cmdlog.start(rundir)
    cmdlog.add([py, *argv], rundir)
    sig = _sig(py, argv, srcs)
    prev = input.memento or {}
    if not input.changed and prev.get("sig") == sig and os.path.isfile(img):
        return TaskDataResult(changed=False, output=out, memento=prev)
    if await _run(py, argv, rundir, "pssc_build.log") != 0:
        return TaskDataResult(status=1, changed=True)
    return TaskDataResult(status=0, changed=True, output=out,
                          memento={"sig": sig})


async def PssvmSvApi(ctxt, input):
    """The platform's image (no exports: the platform declares the root and
    its imports, the labs add the actions) and its `pssc sv-api` package."""
    from dv_flow.mgr import FileSet, TaskDataResult
    py = _python()
    rundir = input.rundir
    os.makedirs(rundir, exist_ok=True)
    root = _param(input, "root", "pss_top")
    img = os.path.join(rundir, root + "_plat.zbc")
    pkg = os.path.join(rundir, root + "_rt_pkg.sv")
    srcs = _pss_sources(input)
    build = ["-m", "pssc", "build", *srcs, "--root", root, "--api",
             "--image", img]
    api = ["-m", "pssc", "sv-api", img, "-o", pkg]

    out = [FileSet(src=input.name, filetype="systemVerilogSource",
                   basedir=rundir, files=[os.path.basename(pkg)])]
    cmdlog.start(rundir)
    cmdlog.add([py, *build], rundir)
    cmdlog.add([py, *api], rundir)
    sig = _sig(py, build + api, srcs)
    prev = input.memento or {}
    if not input.changed and prev.get("sig") == sig and os.path.isfile(pkg):
        return TaskDataResult(changed=False, output=out, memento=prev)
    if (await _run(py, build, rundir, "pssc_build.log") != 0
            or await _run(py, api, rundir, "pssc_sv_api.log") != 0):
        return TaskDataResult(status=1, changed=True)
    return TaskDataResult(status=0, changed=True, output=out,
                          memento={"sig": sig})
