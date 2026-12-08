# Lab 06: Activities

## The point

[Lab 05](../05-actions/index.md) built its tests as lists of `do`
statements that ran one at a time, in the order written. To run two
channels at once, a writer would have to start one, start the other, and
then wait for both in a fixed order, by hand. Lab 06 puts the order in an
**activity**: `sequence`, `parallel`, `repeat`, `select`, `if` and
`schedule` say what runs after what and what may overlap. The tool starts
each branch and waits for it.

Two tests use the one `xfer` action (one channel, one copy): one walks
through the activity statements; the other starts three channels at
priority 1, 4 and 7 in a `schedule` and lets the DMA's arbiter decide who
finishes first.

What it shows: **the test says which transfers may overlap; starting them
and waiting for them is the tool's job.**

## Before and after

Before, the UVM arbitration sequence programs every channel, arms them in
a fixed order, then waits for each in index order. After, a `schedule`
lists the three transfers, and each one waits for its own channel's
interrupt.

::::{tab-set}

:::{tab-item} Before: UVM arbitration sequence
```{literalinclude} ../../../platform/uvm/tests/wb_dma_arb_seq.svh
:language: systemverilog
:lines: 40-67
```
:::

:::{tab-item} After: the schedule
```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 51-62
```
:::

:::{tab-item} After: the activity statements
```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 11-49
```
:::

::::

| | UVM sequences | Lab 06 |
|---|---|---|
| Order of transfers | the order of the code | `sequence`, `parallel`, `schedule` |
| Running channels at once | program all, arm all, then poll each | `parallel` / `schedule` branches |
| Waiting for each channel | a loop over the channels, in index order | each `xfer` waits on its own mailbox |
| Repetition and choice | `for` loops, `randcase` | `repeat`, `select` with weights and guards, `if` |

## The construct, explained

**An activity** is the body of a compound action (an action built from
other actions; [lab 07](../07-reuse/index.md#the-construct-explained)
names its sub-actions): the actions it traverses and in what order. Each `do` traverses an action, here `xfer`,
under the constraints in its `with` block. The statements:

- **`sequence { ... }`**: one after the other. This is also what an
  activity does with statements written in a row.
- **`parallel { ... }`**: every branch starts together; the statement
  after it waits until all branches are done.
- **`repeat (i : 3) { ... }`**: the body three times, with the index `i`
  (0, 1, 2) usable in constraints. `repeat (4)` has no index.
- **`select { [w]: ...; }`**: one branch, picked by weight. A branch with
  a guard, `(use_ch3) [3]: ...`, is only a candidate when the guard is
  true; a constraint holds `use_ch3` false, so tag 32 never runs.
- **`if (twice) { ... } else { ... }`**: on a `rand` field of the
  compound action, solved once per run.
- **`schedule { ... }`**: the tool may run the branches in any order or at
  once. Here it starts all three together.

Fields a `do` does not fix (`prio`, `words`, and `ch` for tags 40–42) are
solved again for every traversal.

**The priority.** `start_copy` (in `dma.pss`) now takes a priority and
writes it to the channel's `csr.prio` field (bits 15:13):

```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/dma.pss
:language: pss
:lines: 30-43
```

**Why overlap is safe.** Each channel copies its own block (`0x100 * ch`
to `0x1000 + 0x100 * ch`), and `notify_irq` puts each channel's `csr` in
that channel's mailbox, so two `xfer`s on different channels never share
memory or a mailbox.

`schedule` is a PSS keyword, so the action is called `sched`; the case is
still called `schedule`.

In the PSS standard (LRM), see the chapter on activities (`sequence`,
`parallel`, `schedule`, `repeat`, `select`, `if`).

## How the lab goes

1. Read `scenarios.pss`: the `activities` action, statement by statement,
   then `sched`.
2. Run both cases; check the order of the `start` and `done` lines against
   each statement.
3. In the `schedule` case, look at the bus: the three channels' register
   writes interleave, and the DMA's arbiter picks who finishes first.
4. Exercise: write the `schedule` in `sched`, then try `sequence` and
   `parallel` in its place.

```{mermaid}
flowchart LR
  act["activity<br/>sequence, parallel, schedule"]:::pss
  x1["xfer ch1"]:::pss
  x2["xfer ch2"]:::pss
  x3["xfer ch3"]:::pss
  eng["engine<br/>one thread per branch"]:::gen
  bench["UVM bench"]:::uvm
  dut["DMA<br/>arbiter"]:::dut
  act --> x1 & x2 & x3 --> eng --> bench --> dut
  dut -- "inta" --> bench -- "notify_irq: chs[n].done" --> eng
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The activity says what may overlap; the engine runs each branch, and each
branch wakes on its own channel's interrupt.

## What you'll see

`rundir/lab06.cases.activities_0/sim.log`, seed 1 (first lines):

```text
PSSVM-MSG: xfer 1: ch1 start prio=3 words=10
PSSVM-MSG: xfer 1: ch1 done
PSSVM-MSG: xfer 2: ch2 start prio=5 words=6
PSSVM-MSG: xfer 2: ch2 done
PSSVM-MSG: xfer 10: ch1 start prio=2 words=7
PSSVM-MSG: xfer 11: ch2 start prio=1 words=7
PSSVM-MSG: xfer 10: ch1 done
PSSVM-MSG: xfer 11: ch2 done
```

In the `sequence`, tag 2 starts after tag 1 is done; in the `parallel`,
tags 10 and 11 both start before either is done.
`rundir/lab06.cases.schedule_1/sim.log`:

```text
PSSVM-MSG: xfer 1: ch1 start prio=1 words=16
PSSVM-MSG: xfer 2: ch2 start prio=4 words=16
PSSVM-MSG: xfer 3: ch3 start prio=7 words=16
PSSVM-MSG: xfer 1: ch1 done
PSSVM-MSG: xfer 3: ch3 done
PSSVM-MSG: xfer 2: ch2 done
```

All three start at once. ch1 has a head start and finishes first; then
the arbiter favours priority 7 (ch3) over priority 4 (ch2).

## What's still manual

Every `do` names its channel, so the writer must keep two transfers that
run at once off the same channel. [Lab 07](../07-reuse/index.md) builds
bigger scenarios out of these actions without copying them, and
[lab 08](../08-resources/index.md) makes the channels a resource pool that the tool hands out.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
