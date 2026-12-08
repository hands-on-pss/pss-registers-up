# Lab 09: State

## Goal

Let the tool run the setup a transfer needs, without the test naming it.
This lab makes the engine's setup a state object: whether its interrupts
are routed, and at which priority its transfers run. `setup` outputs a
set-up engine, `shutdown` outputs one that is not, and `xfer` inputs one
and requires it set up. The scenarios name only transfers (and
`shutdown`); the tool infers each `setup`. The lab introduces `state`,
the `initial` field, state `pool`s, `input` and `output` of a state, and
action inference.

## What's manual now

In lab 08, every scenario began with `do route;`, and a scenario that left
it out ran transfers whose interrupts never reached the bench. In a UVM
bench this is a configuration sequence that each test must remember to
start first, and a flag ("configured") that later sequences check. In PSS
the requirement is written once, on the action that has it, and the tool
meets it.

## The code

- Lab 08's [dma.pss](../../labs/08-resources/pss/pss_top/actions/dma.pss)
  is used as it is (the `lab8-src` file set in
  [labs/09-state/flow.yaml](../../labs/09-state/flow.yaml)): the channel and
  `PAUSE` pools, `start_copy` and `notify_irq`.
- [labs/09-state/pss/pss_top/actions/engine.pss](../../labs/09-state/pss/pss_top/actions/engine.pss):
  - `state engine_s { rand bool ready; rand bit[3] prio; ... }`. Its
    constraints `initial -> !ready;` and `initial -> prio == 0;` say what
    the state is before any action has written it: not set up.
  - `pool engine_s eng;` and `bind eng *;`: one state object, which every
    action in `pss_top` reads and writes. It holds one value at a time.
  - `setup` has `output engine_s next;` with `next.ready` and `next.prio`
    in `1..7`. Its body routes the four channels' interrupts
    (`INT_MSK_A = 0xf`).
  - `shutdown` has `input engine_s cur;` and `output engine_s next;` with
    `!next.ready`. Its body masks the interrupts again (`INT_MSK_A = 0`).
- [labs/09-state/pss/pss_top/actions/xfer.pss](../../labs/09-state/pss/pss_top/actions/xfer.pss):
  lab 08's `xfer`, plus `input engine_s cur;` and `constraint cur.ready;`.
  It starts its channel at `cur.prio`, the priority `setup` chose.
- [labs/09-state/pss/pss_top/actions/scenarios.pss](../../labs/09-state/pss/pss_top/actions/scenarios.pss):
  - `infer_init`: two transfers, then two in a `parallel`. No `setup`.
  - `reinit`: a transfer, `shutdown`, a transfer, `shutdown`, an explicit
    `do setup with { next.prio == 7; };`, a transfer.

When an action inputs a state, the tool must find the action that wrote
it. If none in the activity did, or the last one wrote a value that breaks
the input's constraints, the tool infers an action whose output does
satisfy them and runs it first. Here only `setup` can.

The lab lists its files in `flow.yaml` with `engine.pss` first. pssc
rejects `do setup with { next.prio == 7; }` if it reads `scenarios.pss`
before the file that declares `engine_s`.

## Run it

To run this lab on its own, from its folder:
`cd labs/09-state && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/09-state/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab09.tests -u log                 # both cases, seed 1 (C engine)
direnv exec . dfm run lab09.tests -u log -D seed=2       # another seed
direnv exec . dfm run lab09.tests -u log -D engine=py    # on pssc's Python VM
```

The cases write `rundir/lab09.cases.infer_init_0/sim.log`
and `rundir/lab09.cases.reinit_1/sim.log`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab09.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/08-resources/pss/pss_top/actions/dma.pss \
    labs/09-state/pss/pss_top/actions/engine.pss \
    labs/09-state/pss/pss_top/actions/xfer.pss \
    labs/09-state/pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab09.img/pss_top.zbc --export-action pss_top::infer_init \
    --export-action pss_top::reinit
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab09.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/09-state/rundir/lab09.img/`.

## What to observe

- **The setup the test did not name.**
  `grep -o "PSSVM-MSG.*" rundir/lab09.cases.infer_init_0/sim.log`,
  with seed 1:

  ```
  setup: interrupts routed, prio=7
  xfer 1: ch1 start words=13 prio=7
  xfer 1: ch1 done
  xfer 2: ch0 start words=13 prio=7
  xfer 2: ch0 done
  xfer 3: ch1 start words=14 prio=7
  xfer 4: ch3 start words=13 prio=7
  xfer 3: ch1 done
  xfer 4: ch3 done
  ```

  One `setup`, before the first transfer, and none after: once the state
  is set up, it stays so, and every transfer reads the priority `setup`
  chose. The priority is random. With seed 2 it is 1; the Python VM with
  seed 1 picks 5.
- **Setup inferred again after a shutdown.**
  `grep -o "PSSVM-MSG.*" rundir/lab09.cases.reinit_1/sim.log | grep -v done`,
  with seed 1:

  ```
  setup: interrupts routed, prio=7
  xfer 1: ch1 start words=10 prio=7
  shutdown: interrupts masked
  setup: interrupts routed, prio=5
  xfer 2: ch0 start words=13 prio=5
  shutdown: interrupts masked
  setup: interrupts routed, prio=7
  xfer 3: ch0 start words=14 prio=7
  ```

  Three `setup` lines, and the scenario names only the last. The first is
  inferred for `xfer 1`. The second is inferred because `shutdown` left the
  state not set up, and it picks a new priority. The third is the explicit
  one, with `prio == 7`; the tool adds no inferred `setup` in front of it,
  because `setup` does not input the state.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/09-state -o rundir/start/09-state
```

In the starting point, the `shutdown` and the second transfer in `reinit`
(in `scenarios.pss`) are replaced with
`// TODO: shut the engine down, then transfer again (tag 2)`.
Write them, put your `scenarios.pss` in place of the lab's, and run
`dfm run lab09.tests` again. Your answer is right when both cases pass and
the `reinit` log shows three `setup` lines, with a `shutdown` before the
second and third.

## What's still manual

The test still says where each transfer reads and writes: each channel
copies a fixed block (0x100 * ch to 0x1000 + 0x100 * ch). Two transfers
that should use different memory, or one that must not overrun RAM, are
the test writer's job. Lab 10 lets the tool allocate those addresses from
a memory map.
