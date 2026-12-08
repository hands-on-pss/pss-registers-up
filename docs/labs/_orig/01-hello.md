# Lab 01: Hello World

## Goal

Run one PSS action inside the UVM bench and see its output in the UVM log.
The lab introduces the basic shape of a PSS model: a root component
(`pss_top`), an action with an `exec body`, and `extend component`, which
lets a second file add to a component declared somewhere else.

## What's manual now

Every scenario in the bench is a hand-written SystemVerilog sequence, chosen
with `+SEQ=`: see
[wb_dma_sw_copy_vseq.svh](../../platform/uvm/tests/wb_dma_sw_copy_vseq.svh).
A new scenario means a new class, a recompile of the bench, and a new test
entry. In this lab the scenario is PSS, built into an image that the bench
loads when the test runs. The bench is not rebuilt.

## The code

- [platform/pss/pss_top.pss](../../platform/pss/pss_top.pss): the platform
  declares `component pss_top`, which is empty. Every lab adds to it.
- [labs/01-hello/pss/pss_top/actions/entry_a.pss](../../labs/01-hello/pss/pss_top/actions/entry_a.pss):
  the lab's action, `entry_a`, added with `extend component pss_top`. Its
  `exec body` calls `message()` from `std_pkg`.
- [labs/01-hello/flow.yaml](../../labs/01-hello/flow.yaml): the lab's build.
  `pss-src` is the lab's PSS. `img` (`lab.Image`) compiles it, together with
  the platform's PSS and register package, into a `.zbc` image that exports
  `pss_top::entry_a`. `tests` has one case, `hello` (`lab.Case`), which runs
  the action named by `action:`.
- Platform pieces: the generic sequence
  [pss_run_vseq.svh](../../platform/uvm/tests/pss_run_vseq.svh) loads the
  image named by `+pssvm.img` and runs the action named by `+pssvm.run`. The
  lab types are defined as `LabImage` and `LabCase` in
  [platform/uvm/flow.yaml](../../platform/uvm/flow.yaml).

## Run it

Run the lab from its folder:

```sh
cd labs/01-hello
dfm run tests -t hello                # the hello case
dfm run tests -t hello --build dbg    # debug build, with waves
```

`dfm run tests` with no `-t` runs every case in the lab. The first run also
builds the bench. The case writes `rundir/lab01.cases.hello_0/sim.log`; with
`--build dbg` it also writes `waves.fst` there. `entry_a` has nothing random
in it, so the seed does not matter in this lab.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab01.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss ../../platform/pss/pss_top.pss \
    pss/pss_top/actions/entry_a.pss --root pss_top --api \
    --image rundir/lab01.img/pss_top.zbc --export-action pss_top::entry_a
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

## What to observe

- **`message()` in the UVM log.**
  `grep -n "PSS_RUN\|PSSVM-MSG" rundir/lab01.cases.hello_0/sim.log`:

  ```
  ... pss_run_vseq.svh(183) @ 0: uvm_test_top.env.m_init.m_seqr@@vseq [PSS_RUN] running entry_a
  PSSVM-MSG: Hello World!
  ```

- **The generated image and API package.** The lab's image is
  `rundir/lab01.img/pss_top.zbc`. Its build log,
  `pssc_build.log` in the same directory, gives the exported actions and the
  API hash:
  `wrote .../pss_top.zbc: pss_top, 0 test(s), 1 entries, 1 exported action(s), api hash e37fb4ccb0e994fa, ...`.
  The bench's SystemVerilog API package,
  `rundir/platform.uvm.pss-plat-api/pss_top_rt_pkg.sv`, is generated
  from the platform's PSS only. Any lab image with the same imports (the same
  API hash) loads into the same bench build.
- **How `+pssvm.run` picks the action.** The case passes
  `pssvm.run=entry_a` (see `plusargs` in
  `rundir/lab01.cases.hello_0/*.exec_data.json`), and
  `pss_run_vseq` runs that action from the image. Add a second action and a
  second case to run it. The bench is not rebuilt.
- **`extend component pss_top` across two files.** `pss_top` is declared in
  `platform/pss/pss_top.pss` and extended in the lab's `entry_a.pss`. Both
  files are inputs to the image: the `lab.Image` type brings in the
  platform's file.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/01-hello -o rundir/start/01-hello
```

In the copy, the body of `entry_a` is replaced with
`// TODO: print "Hello World!" with message()`. Write the call, copy your
`entry_a.pss` over the lab's (or edit the lab's file directly), and rerun
`dfm run tests -t hello`. Your answer is right when the case passes and the log
shows `PSSVM-MSG: Hello World!`.

## What's still manual

The action prints a message but does not touch the DUT. Lab 02 reads and
writes memory through the platform's address space.
