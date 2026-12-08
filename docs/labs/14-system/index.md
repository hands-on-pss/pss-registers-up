# Lab 14: System

## The point

Labs 01 to 13 ran on a bench with one DMA engine, and `pss_top` held that
engine's registers, channel pool and interrupt handler. A system has
several of each. Lab 14 runs one scenario across two DMA engines on one
bus, each with its own registers, its own four channels and its own
interrupt line, and serves each line with a handler call for that engine
only.

What it shows: **lab 8's DMA unit, moved into a component, is written
once and held twice; an action runs on whichever engine its `comp` is,
and where the scenario does not name an engine, the tool picks one with a
free channel.**

## Before and after

Before, a system test was the unit test copied per engine: the same
sequence with the register base changed, an interrupt service routine per
pin, and the choice of engine for each transfer made in the test. After,
the unit is a component, the system holds two, and the scenario pins
transfers to an engine only where it means to.

::::{tab-set}

:::{tab-item} Before: one copy per engine
A sketch (no such file is in the repository):

```systemverilog
// Engine 0's transfers, then engine 1's: the same code, another base.
fork
  begin  // engine 0, base 'h10000
    run_copy('h10000, 3, 'h0300, 'h1300, 6);
    run_copy('h10000, 1, 'h0100, 'h1100, 13);
  end
  begin  // engine 1, base 'h20000
    run_copy('h20000, 2, 'h2200, 'h3200, 5);
    run_copy('h20000, 0, 'h2000, 'h3000, 12);
  end
join
// ...and one ISR per pin, each reading its own engine's INT_SRC_A
// and waking that engine's waiters.
```
:::

:::{tab-item} After: the engine, once
```{literalinclude} ../../../labs/14-system/pss/pss_top/actions/engine.pss
:language: pss
:lines: 31-55
```
:::

:::{tab-item} After: two engines and the scenario
```{literalinclude} ../../../labs/14-system/pss/pss_top/actions/system.pss
:language: pss
:lines: 18-63
```
:::

::::

| | By hand | Lab 14 |
|---|---|---|
| Each engine's registers | a base address passed to every sequence | `bind_base` places each engine's `regs` once, in `init_up` |
| Each engine's channels | the test tracks which are busy, per engine | a `pool [4] chan_r` in each engine, `bind chans *` |
| Which engine a transfer runs on | chosen in the test | `with { comp == ...; }` where it matters; the solver elsewhere |
| Interrupts | an ISR per pin | one `notify_irq(irq)`; it services engine `irq/2` |

## The construct, explained

**A component held twice.** `dma_engine_c dmas[2];` in `pss_top` makes
two instances of the engine. Everything declared in `dma_engine_c`, its
register block, its mailboxes `chs[4]`, its pools, belongs to each
instance on its own.

**Pools bound to a component.** `pool [4] chan_r chans; bind chans *;`
inside `dma_engine_c` gives each engine its own four channels. An `xfer`
that locks a `chan_r` gets one of its engine's channels, so channel
ids are per engine: two transfers on different engines can both hold
"channel 2". The same holds for `pause_r`: `pause_all` on engine 1 waits
for engine 1's transfers only.

**Actions in a component; `comp`.** `route`, `xfer` and `pause_all` are
declared in `dma_engine_c`. In each, `comp` is the engine instance the
action runs on, so `comp.start_copy(...)` programs that engine and
`comp.chs[id]` is that engine's mailbox. `do dma_engine_c::xfer with {
comp == this.comp.dmas[0]; }` pins a transfer to engine 0; without the
constraint the solver picks an instance whose pool has a free channel.

**Placing registers.** `bind_base` adds a non-allocatable region
([lab 10](../10-memory/index.md#the-construct-explained)) at the
engine's base to the system's address space (`sys_mem`) and points the
engine's register block at it: 0x10000 for engine 0, 0x20000 for
engine 1, the system bench's decode.

**An interrupt handler with an argument.** `notify_irq(int irq)` is the
function the bench calls when a line rises; it passes the line number,
`2*e` for engine `e`'s inta. The handler calls only that engine's
`service()`.

In the PSS standard (LRM), see the chapters on components (component
instances and arrays), resources and pools (pool binding), and the
register model (address spaces and `set_handle`).

## How the lab goes

1. Read `engine.pss`: lab 8's unit as `dma_engine_c`.
2. Read `system.pss`: two engines, the handler and `two_engines`.
3. Run the case on the system bench and follow both engines' transfers
   and interrupts in the log.
4. Run another seed: the tool places transfers 5 to 8 itself.
5. Exercise: write the handler and the pinned transfers.

```{mermaid}
flowchart LR
  pss["engine.pss + system.pss"]:::pss
  img["pssc build<br/>image"]:::gen
  vm["pssvm<br/>two_engines"]:::pss
  vseq["pss_sys_run_vseq<br/>one server per engine"]:::uvm
  e0["engine 0<br/>regs at 0x10000"]:::dut
  e1["engine 1<br/>regs at 0x20000"]:::dut
  ram["shared RAMs"]:::dut
  pss --> img --> vm
  vm -- "register access" --> vseq
  vseq -- "host bus" --> e0
  vseq -- "host bus" --> e1
  e0 --- ram
  e1 --- ram
  e0 -- "inta: notify_irq(0)" --> vseq
  e1 -- "inta: notify_irq(2)" --> vseq
  vseq -- "call_irq" --> vm
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The diagram shows one image driving two engines: the sequence serves register accesses for both, each engine's interrupt comes back to it as `notify_irq`, and both engines share the RAMs.

## What you'll see

Both engines' transfers run at once, and each interrupt is serviced on
its own engine (seed 1, `PSSVM-MSG: ` left out):

```text
xfer 1: e0 ch3 start words=6
xfer 2: e0 ch1 start words=13
xfer 3: e1 ch2 start words=5
xfer 4: e1 ch0 start words=12
e0 isr: src=0x8
xfer 1: e0 ch3 done
e1 isr: src=0x4
xfer 3: e1 ch2 done
```

## What's still manual

The scenario sets up and waits on both engines, but the data each
transfer moved is not checked against the source, and the mapping from
interrupt pin to line number (`2*e`) is written by hand in the bench's
vseq. There is no C version of this lab: the C targets of lab 13 poll
and have no interrupt hook. This is the last lab; the
[reference pages](../../reference/index.md) collect the constructs and
commands of the series.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
