# Lab 06: Activities

## Goal

Say in which order transfers run, and which of them may run at the same
time, without writing the order out by hand. One `xfer` action (one channel,
one copy) is used by two tests: one that walks through the activity
statements (`sequence`, `parallel`, `repeat`, `select` with weights and a
guard, `if`), and one that starts three channels at priority 1, 4 and 7 in a
`schedule` and lets the DMA decide who finishes first. The lab introduces
activities and the statements in them.

## What's manual now

Lab 05's tests were lists of `do` statements that ran one at a time
([labs/05-actions/pss/pss_top/actions/scenarios.pss](../../labs/05-actions/pss/pss_top/actions/scenarios.pss)).
To run two channels at once there, you would start one channel, start the
other, and then wait for both in a fixed order, by hand. The bench's UVM
arbitration test
([platform/uvm/tests/wb_dma_arb_vseq.svh](../../platform/uvm/tests/wb_dma_arb_vseq.svh))
does exactly that: one sequence programs four channels in a fixed order and
then checks them all. Here the activity says what may overlap, and the tool
starts each branch and waits for it.

## The code

- [labs/06-activities/pss/pss_top/actions/dma.pss](../../labs/06-activities/pss/pss_top/actions/dma.pss):
  lab 05's register block, mailboxes and interrupt handler. `start_copy` now
  takes a priority and writes it to the channel's `csr.prio` field (CSR bits
  15:13).
- [xfer.pss](../../labs/06-activities/pss/pss_top/actions/xfer.pss): action
  `xfer`.
  - Its `rand` fields are `ch` (in `1..3`), `prio`, `words` (in `4..16`) and
    `tag`, a number the scenario sets so the log shows which `do` ran.
  - Each channel copies its own block (`0x100 * ch` to `0x1000 + 0x100 * ch`),
    so transfers on different channels never share memory and can overlap.
  - `body` prints `start`, calls `start_copy`, waits on the channel's mailbox
    and prints `done`.
  - Action `route` enables the interrupts of channels 1–3 on `inta`.
- [scenarios.pss](../../labs/06-activities/pss/pss_top/actions/scenarios.pss):
  - `activities`: `route`, then a `sequence` (tags 1, 2), a `parallel` (10,
    11), `repeat (i : 3)` with one transfer per channel (20–22), four
    `select`s between ch1 (weight 1, tag 30), ch2 (weight 3, tag 31) and ch3
    (tag 32, guarded by `use_ch3`, which a constraint holds false), and an
    `if` on the `rand bool twice` (tags 40 and 41, or 42).
  - `sched`: `route`, then a `schedule` of three 16-word transfers on ch1,
    ch2 and ch3 at priority 1, 4 and 7.
- [labs/06-activities/flow.yaml](../../labs/06-activities/flow.yaml): two
  cases, `activities` (at `UVM_MEDIUM`) and `schedule` (runs `sched`, at
  `UVM_HIGH`, so the log has a line for each register access).

`schedule` is a PSS keyword, so the action is `sched`; the case is still
called `schedule`.

## Run it

To run this lab on its own, from its folder:
`cd labs/06-activities && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/06-activities/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab06.tests -u log                 # both cases, seed 1 (C engine)
direnv exec . dfm run lab06.tests -u log -D seed=2       # another seed
direnv exec . dfm run lab06.tests -u log -D engine=py    # on pssc's Python VM
direnv exec . dfm run lab06.tests -u log -D build=dbg    # debug build, with waves
```

The cases write `rundir/lab06.cases.activities_0/sim.log`
and `rundir/lab06.cases.schedule_1/sim.log` (and
`waves.fst` beside them with `build=dbg`).

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab06.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/06-activities/pss/pss_top/actions/scenarios.pss \
    labs/06-activities/pss/pss_top/actions/dma.pss \
    labs/06-activities/pss/pss_top/actions/xfer.pss --root pss_top --api \
    --image rundir/lab06.img/pss_top.zbc --export-action pss_top::activities \
    --export-action pss_top::sched
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab06.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/06-activities/rundir/lab06.img/`.

## What to observe

- **The activity statements.**
  `grep -o "PSSVM-MSG.*" rundir/lab06.cases.activities_0/sim.log`
  with seed 1:

  ```
  PSSVM-MSG: xfer 1: ch1 start prio=3 words=10
  PSSVM-MSG: xfer 1: ch1 done
  PSSVM-MSG: xfer 2: ch2 start prio=5 words=6
  PSSVM-MSG: xfer 2: ch2 done
  PSSVM-MSG: xfer 10: ch1 start prio=2 words=7
  PSSVM-MSG: xfer 11: ch2 start prio=1 words=7
  PSSVM-MSG: xfer 10: ch1 done
  PSSVM-MSG: xfer 11: ch2 done
  PSSVM-MSG: xfer 20: ch1 start prio=2 words=7
  PSSVM-MSG: xfer 20: ch1 done
  PSSVM-MSG: xfer 21: ch2 start prio=7 words=6
  ...
  PSSVM-MSG: xfer 31: ch2 start prio=3 words=15
  ...
  PSSVM-MSG: xfer 42: ch1 start prio=1 words=5
  PSSVM-MSG: xfer 42: ch1 done
  ```

  In the `sequence`, tag 2 starts only after tag 1 is done. In the
  `parallel`, tags 10 and 11 both start before either is done, and tag 20
  waits for both. `repeat (i : 3)` runs ch1, ch2, ch3 in turn. Each `select`
  picks one branch, never tag 32 (its guard is false); with seed 2 the four
  picks are 31, 31, 31, 30. The `if` is decided by `twice`, which is solved
  once per run: seeds 1 to 4 solve it false (tag 42), seed 5 solves it true
  (tags 40 and 41). Fields the scenario does not fix (`prio`,
  `words`, and `ch` for tags 40–42) are solved anew for every `do`.
- **The schedule.**
  `grep -o "PSSVM-MSG.*" rundir/lab06.cases.schedule_1/sim.log`:

  ```
  PSSVM-MSG: xfer 1: ch1 start prio=1 words=16
  PSSVM-MSG: xfer 2: ch2 start prio=4 words=16
  PSSVM-MSG: xfer 3: ch3 start prio=7 words=16
  PSSVM-MSG: xfer 1: ch1 done
  PSSVM-MSG: xfer 3: ch3 done
  PSSVM-MSG: xfer 2: ch2 done
  ```

  All three start at once. ch1 has a head start (its `csr` write, which
  starts the channel, is the first on the bus) and finishes first; after
  that the DMA's arbiter gives the bus to the higher priority, so ch3
  (priority 7) finishes before ch2 (priority 4). Each `xfer` is woken by its
  own channel's interrupt: the handler reads `INT_SRC_A` (`'h2`, then `'h8`,
  then `'h4`) and puts the channel's `csr` in that channel's mailbox. The
  order is the same with seed 2 and on both engines.
- **The overlap on the bus.** `grep "PSS_IMP" .../schedule_1/sim.log`: the
  `W>` line is where an access starts and the `W` line where it ends.

  ```
  ... @ 11500: reporter [PSS_IMP] W> regs.bank[1].sz 'h00000010
  ... @ 11500: reporter [PSS_IMP] W> regs.bank[2].sz 'h00000010
  ... @ 11500: reporter [PSS_IMP] W> regs.bank[3].sz 'h00000010
  ... @ 15500: reporter [PSS_IMP] W regs.bank[1].sz 'h00000010
  ... @ 19500: reporter [PSS_IMP] W regs.bank[2].sz 'h00000010
  ... @ 23500: reporter [PSS_IMP] W regs.bank[3].sz 'h00000010
  ```

  The three branches' first writes are all in flight at 11.5 ns; the
  register model puts them on the Wishbone bus one after another (look for
  them in `waves.fst` with `build=dbg`). The
  writes of the three channels then interleave, ending with the three
  `csr` writes (`'h00062019`, `'h00068019`, `'h0006e019`: PRIO 1, 4, 7 in
  bits 15:13).

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/06-activities -o rundir/start/06-activities
```

In the starting point, the `schedule` in `sched` (in `scenarios.pss`) is
replaced with
`// TODO: three 16-word transfers on ch1..3 at PRIO 1, 4, 7, in any order or at once`.
Write it, put your `scenarios.pss` in place of the lab's, and run
`dfm run lab06.tests` again. Your answer is right when both cases pass and
the `schedule` log shows the three `start` lines before any `done`, and
`ch3 done` before `ch2 done`. Try `sequence` and `parallel` in place of
`schedule`: `sequence` finishes each channel before starting the next, so
priority makes no difference; `parallel` gives the same order as
`schedule` here.

## What's still manual

Every `do` says which channel it uses, so the test writer must keep two
transfers that run at once off the same channel. Lab 07 builds bigger
scenarios out of these actions without copying them, and lab 08 makes the
channels a resource pool that the tool hands out.
