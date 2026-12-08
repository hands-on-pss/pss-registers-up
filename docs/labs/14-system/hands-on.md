# Lab 14: System: hands-on

## Goal

Run one scenario across two DMA engines at once on a system bench, with
each engine's interrupt served by its own handler call. The lab moves
lab 8's DMA unit (register block, channel pool, PAUSE, handler and
actions) into a component, puts two of them in `pss_top`, and passes the
interrupt line to the handler so it services only the engine that raised
it. Why, and what the constructs are: [the lab's description](index.md).

## What's manual now

Labs 01 to 13 ran on a bench with one engine, and `pss_top` held that
engine's registers, pools and handler. A system has several: two DMA
engines on one bus, each with its own registers, its own channels and its
own interrupt pin. By hand, the system test is a second copy of each unit
sequence with the register base changed, an interrupt service routine per
pin, and a choice, made in the test, of which engine each transfer runs
on ([before and after](index.md#before-and-after)). Here the unit's
actions are written once and run on either engine; the tool picks the
engine where the test does not.

## The code

**The engine.** `labs/14-system/pss/pss_top/actions/engine.pss` holds
`dma_engine_c`, [lab 8](../08-resources/index.md)'s unit in a component:
its register block `regs`, four mailboxes `chs[4]`, a pool of four
`chan_r` and one `pause_r`, each bound to the component, and `bind_base`,
which places the registers in the system's address space. `service` is
lab 8's `notify_irq`, now on the engine: read INT_SRC_A, and for each
pending channel read its CSR and hand it to the action waiting on it:

```{literalinclude} ../../../labs/14-system/pss/pss_top/actions/engine.pss
:language: pss
:lines: 72-83
```

`xfer` is lab 8's, moved into the component. `comp` is the engine it runs
on and `ch` one of that engine's channels; each channel copies its block
of the engine's RAM area to the block 0x1000 above it:

```{literalinclude} ../../../labs/14-system/pss/pss_top/actions/engine.pss
:language: pss
:lines: 94-113
```

`route` and `pause_all` are lab 8's too.

**The system.** `labs/14-system/pss/pss_top/actions/system.pss` holds
two engines, `dmas[2]`, bound in `init_up` to 0x10000 and 0x20000 (the
system bench's register decode) with RAM areas 0x0000 and 0x2000. The
handler gets the line that rose, `2*e` for engine `e`'s inta, and
services that engine only:

```{literalinclude} ../../../labs/14-system/pss/pss_top/actions/system.pss
:language: pss
:lines: 28-36
```

`two_engines` routes both engines; runs two transfers pinned to each
engine in parallel; four that name no engine; then PAUSE on engine 1
beside a transfer on engine 0:

```{literalinclude} ../../../labs/14-system/pss/pss_top/actions/system.pss
:language: pss
:lines: 38-62
```

**The lab's build.** `labs/14-system/flow.yaml`: the image exports
`pss_top::two_engines`, and the case `two_engines` uses
`platform.SysCase`, the system bench's case.

**The bench.** `platform/system` is the platform's: two `wb_dma_top`
engines on one host bus, registers decoded at 0x10000 and 0x20000, two
data RAMs shared by both engines, and one interrupt line per engine pin
(`platform/system/tb/hdl_sys_top.sv`). Its vseq,
`platform/system/tests/pss_sys_run_vseq.svh`, runs one interrupt server
per engine; each waits for its engine's inta and calls the model's
handler with line `2*e`:

```{literalinclude} ../../../platform/system/tests/pss_sys_run_vseq.svh
:language: systemverilog
:lines: 44-58
```

## Run it

From the lab's folder:

```sh
cd labs/14-system
dfm run tests                   # the case two_engines, seed 1
dfm run tests -D seed=2         # another seed
```

The first run builds the system bench (its own simulator image, not the
one-engine bench of labs 01 to 13). The case writes
`rundir/lab14.cases.two_engines_0/sim.log`, and the run ends with the
suite report:

```text
╭───────────────────────────── Tests (1/1 passed) ─────────────────────────────╮
│ all 1 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab14.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/engine.pss \
    pss/pss_top/actions/system.pss --root pss_top --api \
    --image rundir/lab14.img/pss_top.zbc \
    --export-action pss_top::two_engines
```

It is the same command as in every lab: `engine.pss` comes before
`system.pss` on the line because `system.pss` names `dma_engine_c`.
What is new is the bench the image runs on. The case runs it on the
system bench's simulator image (dfm's `platform.sys.sim-img`, built from
`platform/system`) instead of the one-engine bench, and the system vseq
starts one interrupt server per engine.

## What to observe

- **Engines at once, interrupts per engine.** The model's messages:

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab14.cases.two_engines_0/sim.log
  ```

  Seed 1 starts:

  ```text
  PSSVM-MSG: xfer 1: e0 ch3 start words=6
  PSSVM-MSG: xfer 2: e0 ch1 start words=13
  PSSVM-MSG: xfer 3: e1 ch2 start words=5
  PSSVM-MSG: xfer 4: e1 ch0 start words=12
  PSSVM-MSG: e0 isr: src=0x8
  PSSVM-MSG: xfer 1: e0 ch3 done
  PSSVM-MSG: e1 isr: src=0x4
  PSSVM-MSG: xfer 3: e1 ch2 done
  PSSVM-MSG: e0 isr: src=0x2
  PSSVM-MSG: xfer 2: e0 ch1 done
  PSSVM-MSG: e1 isr: src=0x1
  PSSVM-MSG: xfer 4: e1 ch0 done
  ```

  All four transfers start before any is done. Each `isr` line reads one
  engine's INT_SRC_A and wakes that engine's waiter: `src=0x8` on engine
  0 is channel 3, the channel `xfer 1` locked. The bench's lines show
  which handler call each came from:

  ```sh
  grep -o "engine . inta high.*" rundir/lab14.cases.two_engines_0/sim.log
  ```

  ```text
  engine 0 inta high: calling notify_irq(0)
  engine 1 inta high: calling notify_irq(2)
  ...
  ```

- **Channel ids per engine.** Each engine's pool hands out its own
  channels 0 to 3: `xfer 2` holds e0's ch1 while `xfer 4` holds e1's ch0,
  and later `xfer 5` (e0 ch2) and `xfer 3` (e1 ch2) both used "channel 2"
  on different engines.

- **Engines the tool chose.** Transfers 5 to 8 name no engine:

  ```text
  PSSVM-MSG: xfer 5: e0 ch2 start words=16
  PSSVM-MSG: xfer 6: e0 ch1 start words=13
  PSSVM-MSG: xfer 7: e1 ch3 start words=10
  PSSVM-MSG: xfer 8: e0 ch0 start words=11
  ```

  Seed 1 put three on engine 0 and one on engine 1. Seed 2 split them the
  same way, on other channels (`e0 ch1`, `e0 ch3`, `e1 ch0`, `e0 ch0`),
  with other sizes.

- **PAUSE per engine.** The run ends:

  ```text
  PSSVM-MSG: xfer 9: e0 ch2 start words=9
  PSSVM-MSG: pause_all: e1 PAUSE=1
  PSSVM-MSG: e0 isr: src=0x4
  PSSVM-MSG: xfer 9: e0 ch2 done
  ```

  Engine 1 is paused while `xfer 9` copies on engine 0, and engine 0's
  transfer finishes: engine 1's `pause_r` does not hold engine 0's
  `xfer`. Both seeds pass, each with 28 messages.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/14-system -o rundir/start/14-system
```

In the copy's `system.pss`, `notify_irq` has an empty body (`// TODO:
service only engine irq/2`) and the first `parallel` of `two_engines` is
gone (`// TODO: two transfers on each engine at once, tags 1..4`). Write
both, copy your `system.pss` over the lab's (or edit the lab's file
directly), and run the case. Your answer is right when the case passes
and transfers 1 and 2 ran on `e0`, 3 and 4 on `e1`, all four started
before any of them is done.

## What's still manual

The scenario sets up and waits on both engines, but the data each
transfer moved is not checked against the source, and the mapping from
interrupt pin to line number (`2*e`) is written by hand in the bench's
vseq. There is no C version of this lab: the C targets of lab 13 poll
and have no interrupt hook.

This is the last lab of the series. The [labs index](../index.md) lists
them all; the [reference pages](../../reference/index.md) collect the
constructs, commands and layout they used.
