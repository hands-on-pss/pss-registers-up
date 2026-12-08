# Lab 01: Hello World: hands-on

## Goal

Run one PSS action inside the UVM bench and see its message in the UVM log.
Why, and what the action is: [the lab's description](index.md).

## What's manual now

Every scenario is a hand-written UVM sequence, compiled into the bench.
Here the scenario is PSS, loaded when the test runs
([before and after](index.md#before-and-after)).

## The code

**The platform's root component.** `platform/pss/pss_top.pss` declares
`pss_top`, empty. Every lab adds to it.

```{literalinclude} ../../../platform/pss/pss_top.pss
:language: pss
:start-at: "component pss_top"
```

**The lab's action.** `labs/01-hello/pss/pss_top/actions/entry_a.pss` adds
`entry_a` with `extend component pss_top`. Its `exec body` calls
`message()` from `std_pkg`.

```{literalinclude} ../../../labs/01-hello/pss/pss_top/actions/entry_a.pss
:language: pss
:start-at: "import std_pkg"
```

**The lab's build.** `labs/01-hello/flow.yaml`: `pss-src` is the lab's
PSS; `img` (`platform.Image`) compiles it, with the platform's PSS and
register package, into an image that exports `pss_top::entry_a`; `cases`
has one case, `hello` (`platform.Case`), which runs the action named by
`action:`.

```{literalinclude} ../../../labs/01-hello/flow.yaml
:language: yaml
:start-at: "  - export: pss-src"
:end-before: "  # The starting point"
```

**The bench side.** The generic sequence `pss_run_vseq` loads the image
named by `+pssvm.img` and runs the action named by `+pssvm.run`. It is the
same for every lab; [How PSS gets into the bench](../../design/pss-in-bench.md)
walks through it.

## Run it

From the lab's folder:

```sh
cd labs/01-hello
dfm run tests -t hello                # the hello case
dfm run tests -t hello --build dbg    # debug build, with waves
```

`dfm run tests` with no `-t` runs every case in the lab (here there is
one). The first run also builds the bench, which takes a few minutes; later
runs reuse it. The case writes `rundir/lab01.cases.hello_0/sim.log`; with
`--build dbg` it also writes `waves.fst` there. `entry_a` has nothing random
in it, so the seed does not matter in this lab.

The run ends with the suite report:

```text
╭───────────────────────────── Tests (1/1 passed) ─────────────────────────────╮
│ all 1 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab01.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/entry_a.pss \
    --root pss_top --api --image rundir/lab01.img/pss_top.zbc \
    --export-action pss_top::entry_a
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes
from `platform/rdl/`. The bench's SystemVerilog API is built once for every
lab ([Build flow](../../design/flows.md)).

## What to observe

- **`message()` in the UVM log.**

  ```sh
  grep -n "PSS_RUN\] running\|PSSVM-MSG" rundir/lab01.cases.hello_0/sim.log
  ```

  ```text
  ... pss_run_vseq.svh(195) @ 0: uvm_test_top.env.m_init.m_seqr@@vseq [PSS_RUN] running entry_a
  PSSVM-MSG: Hello World!
  ```

- **The image.** `rundir/lab01.img/pss_top.zbc`. Its build log,
  `pssc_build.log` in the same folder, lists what it holds:

  ```text
  wrote .../pss_top.zbc: pss_top, 0 test(s), 1 entries, 1 exported action(s), api hash e37fb4ccb0e994fa, ...
  ```

  The bench's API package is generated from the platform's PSS only, so any
  lab image with the same API hash loads into the same bench build.

- **How the case picks the action.** The case passes `pssvm.run=entry_a`
  (see `plusargs` in `rundir/lab01.cases.hello_0/*.exec_data.json`), and
  `pss_run_vseq` runs that action from the image. A second action and a
  second case would run without rebuilding the bench.

- **`extend component` across two files.** `pss_top` is declared in
  `platform/pss/pss_top.pss` and extended in `entry_a.pss`. Both are inputs
  of the `pssc build` above: `platform.Image` brings in the platform's
  file.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/01-hello -o rundir/start/01-hello
```

In the copy, the body of `entry_a` is replaced with
`// TODO: print "Hello World!" with message()`. Write the call, copy your
`entry_a.pss` over the lab's (or edit the lab's file directly), and rerun
`dfm run tests -t hello` in `labs/01-hello`. Your answer is right when the
case passes and the log shows `PSSVM-MSG: Hello World!`.

## What's still manual

The action prints a message but does not touch the DUT.
[Lab 02](../02-mmio/index.md) reads and writes memory through the
platform's address space.
