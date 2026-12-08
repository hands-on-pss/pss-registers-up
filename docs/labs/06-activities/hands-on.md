# Lab 06: Activities: hands-on

## Goal

Say in which order transfers run, and which of them may run at the same
time, without writing the order out by hand. One `xfer` action (one
channel, one copy) is used by two tests: one that walks through the
activity statements (`sequence`, `parallel`, `repeat`, `select` with
weights and a guard, `if`), and one that starts three channels at priority
1, 4 and 7 in a `schedule` and lets the DMA decide who finishes first.
Why, and what the constructs are: [the lab's description](index.md).

## What's manual now

Lab 05's tests were lists of `do` statements that ran one at a time. To
run two channels at once there, you would start one channel, start the
other, and then wait for both in a fixed order, by hand. The bench's UVM
arbitration sequence, `platform/uvm/tests/wb_dma_arb_seq.svh`, does
exactly that: it programs four channels, arms them in a fixed order, then
polls each in index order
([before and after](index.md#before-and-after)).

## The code

**The register sequences.** `labs/06-activities/pss/pss_top/actions/dma.pss`:
lab 05's register block, mailboxes and interrupt handler. `start_copy` now
takes a priority and writes it to the channel's `csr.prio` field (CSR bits
15:13).

**The action.** `xfer.pss`: action `xfer`, and action `route`, which
enables the interrupts of channels 1–3 on `inta`.

- Its `rand` fields are `ch` (in `1..3`), `prio`, `words` (in `4..16`)
  and `tag`, a number the scenario sets so the log shows which `do` ran.
- Each channel copies its own block (`0x100 * ch` to
  `0x1000 + 0x100 * ch`), so transfers on different channels never share
  memory and can overlap.
- `body` prints `start`, calls `start_copy`, waits on the channel's
  mailbox and prints `done`.

```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/xfer.pss
:language: pss
:start-at: "    action xfer {"
:end-before: "    // Route the done/error"
```

**The tests.** `scenarios.pss`:

- `activities`: `route`, then a `sequence` (tags 1, 2), a `parallel`
  (10, 11), `repeat (i : 3)` with one transfer per channel (20–22), four
  `select`s between ch1 (weight 1, tag 30), ch2 (weight 3, tag 31) and ch3
  (tag 32, guarded by `use_ch3`, which a constraint holds false), and an
  `if` on the `rand bool twice` (tags 40 and 41, or 42).
- `sched`: `route`, then a `schedule` of three 16-word transfers on ch1,
  ch2 and ch3 at priority 1, 4 and 7 (the exercise).

**The lab's build.** `labs/06-activities/flow.yaml`: two cases,
`activities` (at `UVM_MEDIUM`) and `schedule` (runs `sched`, at
`UVM_HIGH`, so the log has a line for each register access).

`schedule` is a PSS keyword, so the action is `sched`; the case is still
called `schedule`.

## Run it

From the lab's folder:

```sh
cd labs/06-activities
dfm run tests                   # both cases, seed 1
dfm run tests -D seed=2         # the same with another seed
```

The cases write `rundir/lab06.cases.activities_0/sim.log` and
`rundir/lab06.cases.schedule_1/sim.log`. The run ends with the suite
report:

```text
╭───────────────────────────── Tests (2/2 passed) ─────────────────────────────╮
│ all 2 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab06.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/scenarios.pss \
    pss/pss_top/actions/dma.pss pss/pss_top/actions/xfer.pss --root pss_top \
    --api --image rundir/lab06.img/pss_top.zbc \
    --export-action pss_top::activities --export-action pss_top::sched
```

The activities are compiled into the image as they are written: the
`parallel` and `schedule` branches become threads the engine starts at run
time, and the `select` and `if` choices are solved by the engine with the
case's seed, not by the build. So `-D seed=2` changes the picks without
rebuilding the image.

## What to observe

- **The activity statements.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab06.cases.activities_0/sim.log
  ```

  With seed 1:

  ```text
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
  PSSVM-MSG: xfer 21: ch2 done
  PSSVM-MSG: xfer 22: ch3 start prio=5 words=11
  PSSVM-MSG: xfer 22: ch3 done
  PSSVM-MSG: xfer 31: ch2 start prio=3 words=15
  PSSVM-MSG: xfer 31: ch2 done
  PSSVM-MSG: xfer 31: ch2 start prio=3 words=13
  PSSVM-MSG: xfer 31: ch2 done
  PSSVM-MSG: xfer 31: ch2 start prio=1 words=9
  PSSVM-MSG: xfer 31: ch2 done
  PSSVM-MSG: xfer 31: ch2 start prio=0 words=15
  PSSVM-MSG: xfer 31: ch2 done
  PSSVM-MSG: xfer 42: ch1 start prio=1 words=5
  PSSVM-MSG: xfer 42: ch1 done
  ```

  In the `sequence`, tag 2 starts only after tag 1 is done. In the
  `parallel`, tags 10 and 11 both start before either is done, and tag 20
  waits for both. `repeat (i : 3)` runs ch1, ch2, ch3 in turn. Each
  `select` picks one branch, by weight (here ch2 all four times), and
  never tag 32: its guard is false. The `if` is decided by `twice`, solved
  once per run: seed 1 solves it false (tag 42). Fields the scenario does
  not fix (`prio`, `words`, and `ch` for tags 40–42) are solved anew for
  every `do`. Rerun with other seeds to see the `select` picks and the
  `if` change.

- **The schedule.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab06.cases.schedule_1/sim.log
  ```

  ```text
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
  (priority 7) finishes before ch2 (priority 4). Each `xfer` is woken by
  its own channel's interrupt: the handler reads `INT_SRC_A` (`'h2`, then
  `'h8`, then `'h4`) and puts the channel's `csr` in that channel's
  mailbox.

- **The overlap on the bus.**

  ```sh
  grep "PSS_IMP" rundir/lab06.cases.schedule_1/sim.log
  ```

  The `W>` line is where an access starts and the `W` line where it ends
  (paths shortened):

  ```text
  ... @ 11500: reporter [PSS_IMP] W> regs.bank[1].sz 'h00000010
  ... @ 11500: reporter [PSS_IMP] W> regs.bank[2].sz 'h00000010
  ... @ 11500: reporter [PSS_IMP] W> regs.bank[3].sz 'h00000010
  ... @ 15500: reporter [PSS_IMP] W regs.bank[1].sz 'h00000010
  ... @ 15500: reporter [PSS_IMP] W> regs.bank[1].adr0 'h00000100
  ... @ 19500: reporter [PSS_IMP] W regs.bank[2].sz 'h00000010
  ```

  The three branches' first writes are all in flight at 11.5 ns; the
  register model puts them on the Wishbone bus one after another (look
  for them in `waves.fst` with `--build dbg`). The writes of the three
  channels then interleave, ending with the three `csr` writes
  (`'h00062019`, `'h00068019`, `'h0006e019`: PRIO 1, 4, 7 in bits 15:13).

- **Compared with UVM.** `wb_dma_arb_seq.svh` arms its channels in one
  loop and collects them in another, in index order; it can do that
  because a finished channel keeps its `INT_SRC` bit until its `csr` is
  read. In the PSS test each transfer waits for itself, and the order
  they finish in shows in the log.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/06-activities -o rundir/start/06-activities
```

In the copy, the `schedule` in `sched` (in `scenarios.pss`) is replaced
with
`// TODO: three 16-word transfers on ch1..3 at PRIO 1, 4, 7, in any order or at once`.
Write it, copy your `scenarios.pss` over the lab's (or edit the lab's file
directly), and rerun `dfm run tests` in `labs/06-activities`. Your answer
is right when both cases pass and the `schedule` log shows the three
`start` lines before any `done`, and `ch3 done` before `ch2 done`.

Then try `sequence` and `parallel` in place of `schedule`. `sequence`
finishes each channel before starting the next, so priority makes no
difference; `parallel` starts all three at once, as `schedule` does here.

## What's still manual

Every `do` says which channel it uses, so the test writer must keep two
transfers that run at once off the same channel.
[Lab 07](../07-reuse/index.md) builds bigger scenarios out of these
actions without copying them, and [lab 08](../08-resources/index.md) makes the channels a resource
pool that the tool hands out.
