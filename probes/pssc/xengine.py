"""Run one pssc probe's root action from ONE compiled .zbc image on both the
Python VM (pyvm) and the C engine (rt-eng), same platform double and seeds.

    python xengine.py <probe-dir-name> <outdir>

Mirrors probes/pssc/run.sh + pssc run (testing/run_cmd.py): translate, lower
the root component once (runner._build_image), write the image to
<outdir>/<probe>.zbc, reload it (ZbcModel.from_bytes) and run that reloaded
model on engine py and engine c through pssc.testing.vm.Session (the same
session pssc run/test use; engine= picks the host). Each run's stdout goes to
<outdir>/<probe>.<eng>.seed<N>.out; a JSON summary line is printed.
"""
import contextlib
import io
import json
import os
import shlex
import subprocess
import sys
import traceback

PROBES = os.path.dirname(os.path.abspath(__file__))


def conf(probe):
    vals = {"tier": "", "sources": "", "root": "", "seeds": "1",
            "expect_error": "", "platform": "WbDma"}
    out = subprocess.run(
        ["bash", "-c", f'. "{probe}/probe.conf"; for k in ' + " ".join(vals)
         + '; do printf "%s=%s\\0" "$k" "${!k}"; done'],
        cwd=PROBES, capture_output=True, text=True)
    for kv in out.stdout.split("\0"):
        if "=" in kv:
            k, v = kv.split("=", 1)
            if v:
                vals[k] = v
    return vals


def in_order(text, expected_file):
    if not os.path.exists(expected_file):
        return None
    want = [l.rstrip("\n") for l in open(expected_file) if l.strip()]
    i = 0
    for line in text.splitlines():
        if i < len(want) and line.startswith(want[i]):
            i += 1
    return None if i == len(want) else "missing: " + want[i]


def main():
    probe, outdir = sys.argv[1], sys.argv[2]
    os.chdir(PROBES)
    sys.path.insert(0, PROBES)
    c = conf(probe)
    res = {"probe": probe, "tier": c["tier"], "expect_error": c["expect_error"]}
    from pssc import driver
    from pssc.testing import runner, vm
    from zuspec.be.bc.model import ZbcModel

    comp, _, action = c["root"].rpartition("::")
    stage = "compile"
    # run.sh greps the whole log of a compile refusal: capture what the
    # front end prints too
    cbuf = io.StringIO()
    cout = contextlib.ExitStack()
    cout.enter_context(contextlib.redirect_stdout(cbuf))
    cout.enter_context(contextlib.redirect_stderr(cbuf))
    try:
        ctx = driver.translate(c["sources"].split())
        if ctx.errors:
            raise RuntimeError("translation: " + str(ctx.errors[0]))
        image = runner._build_image(ctx, comp, debug=True)
        if image.error is not None:
            raise RuntimeError(f"{comp} did not lower: {image.error}") from image.error
        data = image.model.to_bytes()
        with open(os.path.join(outdir, probe + ".zbc"), "wb") as f:
            f.write(data)
        model = ZbcModel.from_bytes(data)
        res["roundtrip_identical"] = model.to_bytes() == data
        # what from_ctx/_build_image add on the Python side, not in the bytes
        for attr in ("allows",):
            if hasattr(image.model, attr) and not hasattr(model, attr):
                setattr(model, attr, getattr(image.model, attr))
        image.model = model
        entry = model.entries.get(c["root"], model.entries.get(action))
        if entry is None:
            raise RuntimeError(f"no entry {c['root']}")
        entry = entry.coro if hasattr(entry, "coro") else entry
        hosted = vm.load_platform("py:dma_platform:" + c["platform"])
        fields = runner._action_fields(ctx, c["root"])
        # run_cmd prints the lowering warnings (stderr; run.sh logs them)
        warn = "".join(str(w) + "\n" for w in image.warnings)
    except Exception as e:
        import re
        cout.close()
        msg = f"{type(e).__name__}: {e}"
        errs = "".join(str(x) + "\n" for x in getattr(locals().get("ctx"), "errors", None) or [])
        for x in (e, e.__cause__):
            errs += "".join(str(y) + "\n" for y in getattr(x, "errors", None) or [])
            loc = getattr(x, "loc", None)
            if getattr(loc, "file", None):
                errs += "%s:%d: %s\n" % (os.path.basename(loc.file), loc.line, x)
        text = cbuf.getvalue() + errs + msg
        ok = bool(c["expect_error"] and re.search(c["expect_error"], text))
        res.update(stage=stage, compile_error=msg.splitlines()[0][:300], compile_expected=ok)
        # a compile refusal is the same for both engines
        v = {"verdict": "PASS" if ok else "FAIL",
             "why": "expected compile error" if ok else "compile: " + msg.splitlines()[0][:200]}
        res["py"], res["c"] = v, dict(v)
        print(json.dumps(res))
        return
    cout.close()
    for eng in ("py", "c"):
        r = {"verdict": "PASS", "why": ""}
        for seed in c["seeds"].split():
            buf = io.StringIO()
            err = None
            with contextlib.redirect_stdout(buf):
                try:
                    session = runner._session_for(image, int(seed), hosted,
                                                  engine=eng, test=c["root"])
                    session.out = print
                    _, failed, _ = session.run_entry(
                        entry, c["root"], seed=int(seed), field_names=fields,
                        setup=image.setup, teardown=image.teardown)
                    if failed:
                        err = f"{failed} check(s) failed"
                        print(f"FAIL {c['root']} seed={seed}: {err}")
                        for f in getattr(session, "findings", None) or ():
                            print(f"FINDING {f.name}: {f.what}")
                    else:
                        print(f"PASS {c['root']} seed={seed}")
                except Exception as e:
                    err = f"{type(e).__name__}: {e}"
                    print(f"FAIL {c['root']} seed={seed}: {err}")
                    traceback.print_exc(file=buf)
            text = warn + buf.getvalue()
            with open(os.path.join(outdir, f"{probe}.{eng}.seed{seed}.out"), "w") as f:
                f.write(text)
            if err and c["expect_error"]:
                import re
                # run.sh greps the whole log (output, warnings, error)
                if re.search(c["expect_error"], text + err):
                    r.update(verdict="PASS", why="expected error")
                else:
                    r.update(verdict="FAIL", why=f"seed {seed}: wrong error: {err}".splitlines()[0][:300])
                break
            if err:
                r.update(verdict="FAIL", why=f"seed {seed}: {err}".splitlines()[0][:300])
                break
            if c["expect_error"]:
                r.update(verdict="FAIL", why=f"seed {seed}: expected error, ran clean")
                break
            m = in_order(text, f"{probe}/expected.txt")
            if m:
                r.update(verdict="FAIL", why=f"seed {seed}: {m}")
                break
            chk = f"{probe}/check"
            if os.access(chk, os.X_OK):
                p = subprocess.run(["./" + chk, os.path.join(outdir, f"{probe}.{eng}.seed{seed}.out")],
                                   capture_output=True, text=True)
                if p.returncode:
                    r.update(verdict="FAIL", why=f"seed {seed}: check: {(p.stdout + p.stderr).strip()[:200]}")
                    break
        res[eng] = r
    print(json.dumps(res))


if __name__ == "__main__":
    main()
