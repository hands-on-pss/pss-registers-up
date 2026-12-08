# Lab 08: Resources: hands-on

## Goal

Let the tool hand each transfer a DMA channel instead of having the test
pick one. This lab makes the four channels a resource pool. A transfer
`lock`s a channel from it and uses the channel the tool gives it. The
engine's global `PAUSE` bit becomes a pool of one, which transfers `share`
and the action that sets it `lock`s. Why, and what the constructs are:
[the lab's description](index.md).

## What's manual now

In labs 05 to 07, `xfer` picked its channel as a `rand` field (`ch` in
`1..3`), and the test had to keep transfers that run at once off the same
channel: lab 06 wrote `ch == 1`, `ch == 2`, `ch == 3` into each `do`. In a
UVM bench this is an arbiter, or a semaphore per channel that each
sequence must remember to take. In PSS the channels are declared once, as
a pool, and each action states what it needs from it
([before and after](index.md#before-and-after)).

## The code

**The pools.** `labs/08-resources/pss/pss_top/actions/dma.pss` has lab
06's `start_copy` and `notify_irq`, plus two resource types and their
pools:

- `resource chan_r {}` and `pool [4] chan_r chans;`: one instance per
  channel. An instance's `instance_id` (0..3) is its channel number.
- `resource pause_r {}` and `pool [1] pause_r pause;`: one instance, the
  right to have the engine running.
- `bind chans *;` and `bind pause *;` make the pools available to every
  action in `pss_top`.

```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/dma.pss
:language: pss
:lines: 25-43
```

**The actions.** `xfer.pss`:

- `xfer` has `lock chan_r ch;` and `share pause_r run;` instead of a
  `rand ch`. Its body uses `ch.instance_id` as the channel number. Each
  channel copies its own block (`0x100 * ch` to `0x1000 + 0x100 * ch`).
- `pause_all` has `lock pause_r run;`. It writes 1 to the global `CSR`
  (`PAUSE`), reads it back, and writes 0.
- `route` routes all four channels' interrupts (`INT_MSK_A = 0xf`).

```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 39-50
```

**The tests.** `scenarios.pss`:

- `pool_xfers`: four transfers in a `parallel` (the exercise), then
  `pause_all`, then two more in a `parallel`. No `do` names a channel.
- `overcommit`: six transfers in one `schedule`, more than the pool has.

```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 11-42
```

Two transfers that run at the same time never get the same channel: a
`lock` is exclusive. Any number of actions can `share` an instance, but
not while another action `lock`s it. So `pause_all` runs only after every
transfer before it has finished, and the transfers after it wait for it
to finish.

**The lab's build.** `labs/08-resources/flow.yaml`: two cases, `pool`
(runs `pool_xfers`) and `overcommit`, both at `UVM_MEDIUM`.

## Run it

From the lab's folder:

```sh
cd labs/08-resources
dfm run tests                   # both cases, seed 1
dfm run tests -D seed=2         # the same with another seed
```

The cases write `rundir/lab08.cases.pool_0/sim.log` and
`rundir/lab08.cases.overcommit_1/sim.log`. The run ends with the suite
report:

```text
╭───────────────────────────── Tests (2/2 passed) ─────────────────────────────╮
│ all 2 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab08.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/scenarios.pss \
    pss/pss_top/actions/dma.pss pss/pss_top/actions/xfer.pss --root pss_top \
    --api --image rundir/lab08.img/pss_top.zbc \
    --export-action pss_top::pool_xfers --export-action pss_top::overcommit
```

The build needs nothing new for resources: the pools are ordinary
declarations in `dma.pss`. Which channel each transfer gets is decided
when the scenario is solved at run time, from the seed, so one image
serves every seed.

## What to observe

- **The channels the tool assigned.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab08.cases.pool_0/sim.log
  ```

  With seed 1:

  ```text
  PSSVM-MSG: xfer 1: ch2 start words=9
  PSSVM-MSG: xfer 2: ch1 start words=13
  PSSVM-MSG: xfer 3: ch3 start words=13
  PSSVM-MSG: xfer 4: ch0 start words=6
  PSSVM-MSG: xfer 1: ch2 done
  PSSVM-MSG: xfer 3: ch3 done
  PSSVM-MSG: xfer 4: ch0 done
  PSSVM-MSG: xfer 2: ch1 done
  PSSVM-MSG: pause_all: PAUSE=1
  PSSVM-MSG: xfer 5: ch1 start words=4
  PSSVM-MSG: xfer 6: ch0 start words=15
  PSSVM-MSG: xfer 5: ch1 done
  PSSVM-MSG: xfer 6: ch0 done
  ```

  The four parallel transfers start together on four different channels,
  in an order the solver picked. `pause_all` waits until all four are
  done. The engine reads back `PAUSE=1`, and the last two transfers start
  only after `pause_all` has cleared it. With seed 2 the first four get
  ch2, ch3, ch0, ch1, and the last two ch2 and ch0.

- **More transfers than channels.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab08.cases.overcommit_1/sim.log
  ```

  With seed 1:

  ```text
  PSSVM-MSG: xfer 2: ch1 start words=5
  PSSVM-MSG: xfer 2: ch1 done
  PSSVM-MSG: xfer 3: ch1 start words=9
  PSSVM-MSG: xfer 3: ch1 done
  PSSVM-MSG: xfer 4: ch1 start words=13
  PSSVM-MSG: xfer 4: ch1 done
  PSSVM-MSG: xfer 1: ch0 start words=6
  PSSVM-MSG: xfer 1: ch0 done
  PSSVM-MSG: xfer 5: ch1 start words=12
  PSSVM-MSG: xfer 5: ch1 done
  PSSVM-MSG: xfer 6: ch0 start words=6
  PSSVM-MSG: xfer 6: ch0 done
  ```

  All six transfers run, each `start` followed by its `done`. A `schedule`
  need not run its members at once
  ([lab 06](../06-activities/index.md#the-construct-explained)), so six
  transfers on four channels are legal. pssc runs them one at a time, in
  a random order, on whichever channel is free. The channels can repeat,
  because no two of the transfers overlap. With seed 2 the order is
  5, 3, 4, 6, 2, 1.

- **Compared with UVM.** Nothing in the test or in `xfer` takes or gives
  back a channel: the claim is a line in the action, and the solver
  checks every scenario against the pool before it runs.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/08-resources -o rundir/start/08-resources
```

In the copy, the first `parallel` in `pool_xfers` (in `scenarios.pss`) is
replaced with
`// TODO: four transfers at once, tags 1..4, each on a channel the pool picks`.
Write it, copy your `scenarios.pss` over the lab's (or edit the lab's file
directly), and rerun `dfm run tests` in `labs/08-resources`. Your answer
is right when both cases pass and the `pool` log shows four `start` lines,
on four different channels, before the first `done`.

Then add a fifth transfer to that `parallel`. It still builds, but the
`pool` case fails: five transfers that must all run at once cannot each
lock one of four channels, and the error points at the `parallel`. A
`parallel` is not served by waiting; a `schedule` is, as the `overcommit`
case shows.

## What's still manual

The test still says which actions run: a transfer, then `pause_all`, then
more transfers. If a transfer needs the engine set up first, the test has
to remember to `do` that setup itself. [Lab 09](../09-state/index.md)
lets the tool find and insert an action that puts the system in the state
another action needs.
