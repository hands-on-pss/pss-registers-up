# Lab 08: Resources

## The point

In labs 05 to 07 each transfer picked its channel as a `rand` field, and
the test had to keep transfers that run at once off the same channel:
[lab 06](../06-activities/index.md) wrote `ch == 1`, `ch == 2` into each
`do`. Lab 08 declares the four DMA channels once, as a **resource pool**,
and each transfer **`lock`s** one. The engine's global `PAUSE` bit
becomes a pool of one, which transfers **`share`** and the action that
sets `PAUSE` locks.

What it shows: **the tool hands out the channels, and never gives one
channel to two transfers that run at the same time.**

## Before and after

Before, the channel is a field of the transfer and the test pins it. After,
the transfer says what it needs, and no `do` names a channel.

::::{tab-set}

:::{tab-item} Before: lab 06 pins each channel
```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 26-29
```

and in lab 06's `xfer`:

```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 16
```
:::

:::{tab-item} After: the pools
```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/dma.pss
:language: pss
:lines: 25-28,40-43
```
:::

:::{tab-item} After: xfer locks a channel
```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 18-37
```
:::

::::

In a UVM bench the same job is an arbiter, or a semaphore per channel
that every sequence must remember to take and give back. A sketch (the
bench in `platform/uvm/` has no such code):

```systemverilog
semaphore ch_sem[4];             // one key per channel, in the env
...
ch_sem[ch].get(1);               // in each sequence, before it programs ch
...
ch_sem[ch].put(1);               // and after its interrupt
```

| | UVM | Lab 08 |
|---|---|---|
| The channels | an array of semaphores, or an arbiter | `pool [4] chan_r chans;` |
| Which channel a step gets | the sequence picks one, then waits for it | the tool picks a free one: `ch.instance_id` |
| One user at a time | `get` / `put`, by hand, in every sequence | `lock chan_r ch;` |
| Many users, or one exclusive | a read/write lock, by hand | `share pause_r run;` / `lock pause_r run;` |
| A step that can never get what it needs | hangs at run time | the solver rejects the scenario |

## The construct, explained

**Resources and pools.** `resource chan_r {}` declares a resource type;
`pool [4] chan_r chans;` in a component makes four instances of it.
`bind chans *;` makes the pool available to every action in the
component. A resource needs no fields: what an action gets from it is
its `instance_id`, here 0 to 3, which this lab uses as the channel
number.

**Lock and share.** An action claims a resource with `lock` (no other
running action may hold the same instance) or `share` (any number of
sharers, but no locker, at once). The tool picks the instance. Two
transfers in a `parallel` therefore get different channels.

**PAUSE as a pool of one.** Every `xfer` shares the one `pause_r`;
`pause_all` locks it. So `pause_all` cannot start until every transfer
before it has finished, and no transfer starts while it runs. The test
does not say so; the claims do.

**Too many claims.** A `parallel` asks for its branches to run at once,
so five branches that each lock one of four channels cannot be
scheduled, and the scenario fails. A `schedule`
([lab 06](../06-activities/index.md#the-construct-explained)) need not
run its members at once, so six transfers in a `schedule` are legal.

In the PSS standard (LRM), see the chapter on resources (`resource`,
`pool`, `bind`, `lock`, `share`) and the scheduling rules for
`parallel` and `schedule` in the chapter on activities.

## How the lab goes

1. Read `dma.pss`: the two resource types and their pools.
2. Read `xfer` and `pause_all` in `xfer.pss`: who locks and who shares.
3. Run the `pool` case: four transfers on four channels, `pause_all`,
   two more.
4. Run the `overcommit` case: six transfers, more than the pool has.
5. Exercise: write the first `parallel`, then add a fifth transfer to it.

```{mermaid}
flowchart LR
  pools["dma.pss<br/>pool [4] chan_r<br/>pool [1] pause_r"]:::pss
  xfer["xfer.pss<br/>xfer: lock chan_r, share pause_r<br/>pause_all: lock pause_r"]:::pss
  scen["scenarios.pss<br/>pool_xfers, overcommit"]:::pss
  img["pssc build<br/>the solver assigns instances"]:::gen
  bench["UVM bench"]:::uvm
  dut["DMA<br/>channels 0..3"]:::dut
  pools --> xfer --> scen --> img --> bench --> dut
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The pools sit in `dma.pss`; `xfer` locks a channel and shares the pause resource, and `pssc build`'s solver picks which instance each transfer gets before the bench drives the DMA.

## What you'll see

`rundir/lab08.cases.pool_0/sim.log`, seed 1:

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

Four transfers start together on four different channels; `pause_all`
waits for all four; the last two start after it. No `do` in the test
names a channel.

## What's still manual

The test still says which actions run, and in what order: a transfer,
then `pause_all`, then more transfers. If a transfer needs the engine set
up first, the test has to remember to `do` that setup.
[Lab 09](../09-state/index.md) lets the tool find and insert the action
that puts the system in the state another action needs.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
