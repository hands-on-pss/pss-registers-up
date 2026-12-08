# Lab 09: State: hands-on

## Goal

Let the tool run the setup a transfer needs, without the test naming it.
This lab makes the engine's setup a state object: whether its interrupts
are routed, and at which priority its transfers run. `setup` outputs a
set-up engine, `shutdown` outputs one that is not, and `xfer` inputs one
and requires it set up. The scenarios name only transfers (and
`shutdown`); the tool infers each `setup`. Why, and what the constructs
are: [the lab's description](index.md).

## What's manual now

In lab 08, every scenario began with `do route;`, and a scenario that left
it out ran transfers whose interrupts never reached the bench. In a UVM
bench this is a configuration sequence that each test must remember to
start first, and a flag ("configured") that later sequences check. In PSS
the requirement is written once, on the action that has it, and the tool
meets it ([before and after](index.md#before-and-after)).

## The code

**Reused from lab 08.** Lab 08's `dma.pss` is used as it is: the channel
and `PAUSE` pools, `start_copy` and `notify_irq`. The `lab8-src` file set
in `labs/09-state/flow.yaml` reads it from `labs/08-resources/pss/`; the
lab does not copy it.

**The state.** `labs/09-state/pss/pss_top/actions/engine.pss`:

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

```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/engine.pss
:language: pss
:lines: 21-53
```

**The transfer.** `xfer.pss` is lab 08's `xfer`, plus
`input engine_s cur;` and `constraint cur.ready;`. It starts its channel
at `cur.prio`, the priority `setup` chose.

```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 13-35
```

**The tests.** `scenarios.pss`:

- `infer_init`: two transfers, then two in a `parallel`. No `setup`.
- `reinit`: a transfer, `shutdown`, a transfer (the exercise), `shutdown`,
  an explicit `do setup with { next.prio == 7; };`, a transfer.

```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 10-34
```

When an action inputs a state, the tool must find the action that wrote
it. If none in the activity did, or the last one wrote a value that breaks
the input's constraints, the tool infers an action whose output does
satisfy them and runs it first. Here only `setup` can.

**The lab's build.** `labs/09-state/flow.yaml`: two cases, `infer_init`
and `reinit`, both at `UVM_MEDIUM`. It lists `engine.pss` before
`scenarios.pss`: pssc rejects `do setup with { next.prio == 7; }` if it
reads `scenarios.pss` before the file that declares `engine_s`.

## Run it

From the lab's folder:

```sh
cd labs/09-state
dfm run tests                   # both cases, seed 1
dfm run tests -D seed=2         # the same with another seed
```

The cases write `rundir/lab09.cases.infer_init_0/sim.log` and
`rundir/lab09.cases.reinit_1/sim.log`. The run ends with the suite
report:

```text
╭───────────────────────────── Tests (2/2 passed) ─────────────────────────────╮
│ all 2 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab09.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss \
    ../08-resources/pss/pss_top/actions/dma.pss \
    pss/pss_top/actions/engine.pss pss/pss_top/actions/xfer.pss \
    pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab09.img/pss_top.zbc --export-action pss_top::infer_init \
    --export-action pss_top::reinit
```

Lab 08's `dma.pss` is read from its own folder, and `engine.pss` comes
before `scenarios.pss`, in the order `flow.yaml` lists them. Which
`setup` actions to infer, and where, is decided when the scenario is
solved at run time, so the image holds no `setup` the scenarios do not
name.

## What to observe

- **The setup the test did not name.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab09.cases.infer_init_0/sim.log
  ```

  With seed 1:

  ```text
  PSSVM-MSG: setup: interrupts routed, prio=7
  PSSVM-MSG: xfer 1: ch1 start words=13 prio=7
  PSSVM-MSG: xfer 1: ch1 done
  PSSVM-MSG: xfer 2: ch0 start words=13 prio=7
  PSSVM-MSG: xfer 2: ch0 done
  PSSVM-MSG: xfer 3: ch1 start words=14 prio=7
  PSSVM-MSG: xfer 4: ch3 start words=13 prio=7
  PSSVM-MSG: xfer 3: ch1 done
  PSSVM-MSG: xfer 4: ch3 done
  ```

  One `setup`, before the first transfer, and none after: once the state
  is set up it stays so, and every transfer reads the priority `setup`
  chose. The priority is random: with seed 2 it is 1.

- **Setup inferred again after a shutdown.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab09.cases.reinit_1/sim.log | grep -v done
  ```

  With seed 1:

  ```text
  PSSVM-MSG: setup: interrupts routed, prio=7
  PSSVM-MSG: xfer 1: ch1 start words=10 prio=7
  PSSVM-MSG: shutdown: interrupts masked
  PSSVM-MSG: setup: interrupts routed, prio=5
  PSSVM-MSG: xfer 2: ch0 start words=13 prio=5
  PSSVM-MSG: shutdown: interrupts masked
  PSSVM-MSG: setup: interrupts routed, prio=7
  PSSVM-MSG: xfer 3: ch0 start words=14 prio=7
  ```

  Three `setup` lines, and the scenario names only the last. The first is
  inferred for `xfer 1`. The second is inferred because `shutdown` left
  the state not set up, and it picks a new priority. The third is the
  explicit one, with `prio == 7`; the tool adds no inferred `setup` in
  front of it, because `setup` does not input the state. With seed 2 the
  three priorities are 1, 4 and 7.

- **Compared with UVM.** No test starts a configuration sequence, and no
  sequence checks a "configured" flag: `xfer` states what it needs, and
  the tool puts `setup` wherever the state does not give it.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/09-state -o rundir/start/09-state
```

In the copy, the first `shutdown` and the second transfer in `reinit` (in
`scenarios.pss`) are replaced with
`// TODO: shut the engine down, then transfer again (tag 2)`.
Write them, copy your `scenarios.pss` over the lab's (or edit the lab's
file directly), and rerun `dfm run tests` in `labs/09-state`. Your answer
is right when both cases pass and the `reinit` log shows three `setup`
lines, with a `shutdown` before the second and third.

## What's still manual

The test still says where each transfer reads and writes: each channel
copies a fixed block (`0x100 * ch` to `0x1000 + 0x100 * ch`). Two
transfers that should use different memory, or one that must not overrun
RAM, are the test writer's job. [Lab 10](../10-memory/index.md) lets the
tool allocate those addresses from a memory map.
