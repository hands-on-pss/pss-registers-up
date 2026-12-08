# Lab 14: System

## Goal

Run one scenario across two DMA engines at once on a system bench, with
each engine's interrupt served by its own handler call. The lab moves lab
8's DMA unit (register block, channel pool, PAUSE, handler and actions)
into a component, puts two of them in `pss_top`, and passes the interrupt
line to the handler so it services only the engine that raised it.

## What's manual now

Labs 01 to 13 ran on a bench with one engine, and `pss_top` held that
engine's registers, pools and handler. A system has several: two DMA
engines on one bus, each with its own registers, its own channels and its
own interrupt pin. By hand, the system test is a second copy of each
unit sequence with the register base changed, an interrupt service routine
per pin, and a choice, made in the test, of which engine each transfer
runs on. Here the unit's actions are written once and run on either
engine; the tool picks the engine where the test does not.

## The code

- [labs/14-system/pss/pss_top/actions/engine.pss](../../labs/14-system/pss/pss_top/actions/engine.pss):
  `dma_engine_c`, lab 8's unit in a component:
  - its register block (`wb_dma_regs_c regs`), four mailboxes `chs[4]`, a
    pool of four `chan_r` and one `pause_r`, each bound to the component
    (`bind chans *`): every engine has its own channels and its own PAUSE.
  - `bind_base`: places the registers at a given address in the system's
    address space, and records the engine's number and RAM area.
  - `start_copy` (lab 8's, unchanged), `service` (lab 8's `notify_irq`:
    read INT_SRC_A, read each pending channel's CSR, wake its waiter).
  - the actions `route`, `xfer` and `pause_all`, lab 8's: `comp` is now
    the engine the action runs on, so `comp.start_copy` programs that
    engine and `ch` is one of its channels.
- [labs/14-system/pss/pss_top/actions/system.pss](../../labs/14-system/pss/pss_top/actions/system.pss):
  - `dmas[2]`, bound in `init_up` to 0x10000 and 0x20000 (the system
    bench's register decode), with RAM areas 0x0000 and 0x2000.
  - `notify_irq(int irq)`: the handler. The bench passes the line that
    rose, `2*e` for engine `e`'s inta; only engine `irq/2` is serviced.
  - `two_engines`: route both engines; two transfers pinned to each engine
    in parallel (`with { comp == this.comp.dmas[0]; }`); four transfers
    in parallel that name no engine; then PAUSE on engine 1 alongside a
    transfer on engine 0.
- [labs/14-system/flow.yaml](../../labs/14-system/flow.yaml): the case
  `two_engines` (`lab.SysCase`).
- The bench is the platform's:
  [platform/system](../../platform/system) holds two `wb_dma` engines on
  shared RAMs, registers decoded at 0x10000 and 0x20000 on one host bus,
  and one interrupt line per engine pin. Its vseq
  ([pss_sys_run_vseq.svh](../../platform/system/tests/pss_sys_run_vseq.svh))
  runs one interrupt server per engine, each calling
  `notify_irq(2*e)` when engine `e`'s inta rises.

## Run it

To run this lab on its own, from its folder:
`cd labs/14-system && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/14-system/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab14.tests -u log
```

`-D seed=N` picks the seed (`-f` to rerun); `-D engine=py` runs the
Python engine. The
case writes `rundir/lab14.cases.two_engines_0/sim.log`;
it passed when that ends with `UVM_ERROR :    0`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab14.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/14-system/pss/pss_top/actions/engine.pss \
    labs/14-system/pss/pss_top/actions/system.pss --root pss_top --api \
    --image rundir/lab14.img/pss_top.zbc --export-action pss_top::two_engines
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab14.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/14-system/rundir/lab14.img/`.

## What to observe

- **Engines at once, interrupts per engine.** In `sim.log` (seed 1,
  `PSSVM-MSG` prefixes left out):

  ```
  xfer 1: e0 ch3 start words=...
  xfer 2: e0 ch1 start words=...
  xfer 3: e1 ch2 start words=...
  xfer 4: e1 ch0 start words=...
  engine 0 inta high: calling notify_irq(0)
  e0 isr: src=0x8
  engine 1 inta high: calling notify_irq(2)
  xfer 1: e0 ch3 done
  e1 isr: src=0x4
  xfer 3: e1 ch2 done
  ```

  Both engines run their transfers at the same time. Each `notify_irq`
  reads only its engine's INT_SRC_A, and wakes only its engine's waiters:
  `src=0x8` on engine 0 is channel 3, the channel `xfer 1` locked.
- **Channel ids per engine.** Each engine's pool hands out channels 0-3
  of its own: transfers 1 and 3 can both hold "channel 2" because they are
  on different engines.
- **Engines the tool chose.** Transfers 5 to 8 name no engine. The solver
  places each on an engine with a free channel (seed 1: three on engine 0,
  one on engine 1); `-D seed=2` gives another split.
- **PAUSE per engine.** `pause_all: e1 PAUSE=1` while `xfer 9` copies on
  engine 0: engine 1's PAUSE does not hold engine 0's transfer.

## Exercise

Generate the starting point:

```sh
packages/python/bin/python tools/mk-start.py labs/14-system -o rundir/start/14-system
```

In the starting point, `notify_irq` has an empty body (`// TODO: service
only engine irq/2`) and the first `parallel` of `two_engines` is gone
(`// TODO: two transfers on each engine at once, tags 1..4`). Write both,
put your `system.pss` in place of the lab's, and run the case. Your answer
is right when the case passes and transfers 1 and 2 ran on `e0`, 3 and 4
on `e1`, started before any of them is done.

## What's still manual

The scenario sets up and waits on both engines, but the data each
transfer moved is not checked against the source, and the mapping from
interrupt pin to line number (`2*e`) is written by hand in the bench's
vseq. There is no C version of this lab: the C targets in lab 13 poll and
have no interrupt hook.
