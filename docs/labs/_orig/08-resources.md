# Lab 08: Resources

## Goal

Let the tool hand each transfer a DMA channel instead of having the test
pick one. This lab makes the four channels a resource pool. A transfer
`lock`s a channel from it and uses the channel the tool gives it. The
engine's global `PAUSE` bit becomes a pool of one, which transfers `share`
and the action that sets it `lock`s. The lab introduces `resource`, `pool`,
`bind`, `lock`, `share` and `instance_id`.

## What's manual now

In labs 05 to 07, `xfer` picked its channel as a `rand` field (`ch` in
`1..3`), and the test had to keep transfers that run at once off the same
channel: lab 06 wrote `ch == 1`, `ch == 2`, `ch == 3` into each `do`.
In a UVM bench this is an arbiter or a semaphore per channel that each
sequence must remember to take. In PSS the channels are declared once, as
a pool, and each action states what it needs from it.

## The code

- [labs/08-resources/pss/pss_top/actions/dma.pss](../../labs/08-resources/pss/pss_top/actions/dma.pss):
  lab 06's `start_copy` and `notify_irq`, plus two resource types and their
  pools:
  - `resource chan_r {}` and `pool [4] chan_r chans;`: one instance per
    channel. An instance's `instance_id` (0..3) is its channel number.
  - `resource pause_r {}` and `pool [1] pause_r pause;`: one instance, the
    right to have the engine running.
  - `bind chans *;` and `bind pause *;` make the pools available to every
    action in `pss_top`.
- [labs/08-resources/pss/pss_top/actions/xfer.pss](../../labs/08-resources/pss/pss_top/actions/xfer.pss):
  - `xfer` has `lock chan_r ch;` and `share pause_r run;` instead of a
    `rand ch`. Its body uses `ch.instance_id` as the channel number. Each
    channel copies its own block (0x100 * ch to 0x1000 + 0x100 * ch).
  - `pause_all` has `lock pause_r run;`. It writes 1 to the global `CSR`
    (`PAUSE`), reads it back, and writes 0.
  - `route` routes all four channels' interrupts (`INT_MSK_A = 0xf`).
- [labs/08-resources/pss/pss_top/actions/scenarios.pss](../../labs/08-resources/pss/pss_top/actions/scenarios.pss):
  - `pool_xfers`: four transfers in a `parallel`, then `pause_all`, then two
    more in a `parallel`. No `do` names a channel.
  - `overcommit`: six transfers in one `schedule`, more than the pool has.

Two transfers that run at the same time never get the same channel: a
`lock` is exclusive. Any number of actions can `share` an instance, but
not while another action `lock`s it. So `pause_all` runs only after
every transfer before it has finished, and the transfers after it wait
for it to finish.

## Run it

To run this lab on its own, from its folder:
`cd labs/08-resources && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/08-resources/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab08.tests -u log                 # both cases, seed 1 (C engine)
direnv exec . dfm run lab08.tests -u log -D seed=2       # another seed
direnv exec . dfm run lab08.tests -u log -D engine=py    # on pssc's Python VM
```

The cases write `rundir/lab08.cases.pool_0/sim.log` and
`rundir/lab08.cases.overcommit_1/sim.log`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab08.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/08-resources/pss/pss_top/actions/scenarios.pss \
    labs/08-resources/pss/pss_top/actions/dma.pss \
    labs/08-resources/pss/pss_top/actions/xfer.pss --root pss_top --api \
    --image rundir/lab08.img/pss_top.zbc --export-action pss_top::pool_xfers \
    --export-action pss_top::overcommit
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab08.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/08-resources/rundir/lab08.img/`.

## What to observe

- **The channels the tool assigned.**
  `grep -o "PSSVM-MSG.*" rundir/lab08.cases.pool_0/sim.log`,
  with seed 1:

  ```
  xfer 1: ch2 start words=9
  xfer 2: ch1 start words=13
  xfer 3: ch3 start words=13
  xfer 4: ch0 start words=6
  xfer 1: ch2 done
  xfer 3: ch3 done
  xfer 4: ch0 done
  xfer 2: ch1 done
  pause_all: PAUSE=1
  xfer 5: ch1 start words=4
  xfer 6: ch0 start words=15
  xfer 5: ch1 done
  xfer 6: ch0 done
  ```

  The four parallel transfers start together on four different channels,
  in an order the solver picked. `pause_all` waits until all four are
  done. The engine reads back `PAUSE=1`, and the last two transfers start
  only after `pause_all` has cleared it. With seed 2 the first four get
  ch2, ch3, ch0, ch1. The Python VM gives the same lines for seed 1,
  except that it puts `xfer 5` on ch3: each engine deals channels its own
  way, but neither ever deals one channel twice at once.
- **More transfers than channels.**
  `grep -o "PSSVM-MSG.*" rundir/lab08.cases.overcommit_1/sim.log`
  shows all six transfers, each `start` followed by its `done`. A
  `schedule` may run its members in any order, at once or one after another
  (LRM 13.3.6), so six transfers on four channels are legal. pssc runs them
  one at a time, in a random order, on whichever channel is free. With
  seed 1 the order is 2, 3, 4, 1, 5, 6. The channels can repeat
  (ch1, ch1, ch1, ch0, ch1, ch0), because no two of them overlap.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/08-resources -o rundir/start/08-resources
```

In the starting point, the first `parallel` in `pool_xfers` (in
`scenarios.pss`) is replaced with
`// TODO: four transfers at once, tags 1..4, each on a channel the pool picks`.
Write it, put your `scenarios.pss` in place of the lab's, and run
`dfm run lab08.tests` again. Your answer is right when both cases pass and
the `pool` log shows four `start` lines, on four different channels,
before the first `done`.

Then add a fifth transfer to that `parallel`. It still builds, but the
`pool` case fails: five transfers that must all run at once cannot each
lock one of four channels. The Python VM names the reason:

```
branch 4 of a parallel cannot lock: '#5' (pss_top::xfer) has no instance of
chans@0 left that the other branches do not lock (LRM 11.3.4: concurrent
claims are not serialized)
```

The C engine reports `solve: unsatisfiable (-21)` at the same line. Both
point at the `parallel`. A `parallel` is not served by waiting; a
`schedule` is, as the `overcommit` case shows.

## What's still manual

The test still says which actions run: a transfer, then `pause_all`, then
more transfers. If a transfer needs the engine set up first, the test has
to remember to `do` that setup itself. Lab 09 lets the tool find and insert
an action that puts the system in the state another action needs.
