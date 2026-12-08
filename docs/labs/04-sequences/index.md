# Lab 04: Sequences as functions

## The point

[Lab 03](../03-registers/index.md) wrote each register inside the action,
in an order the writer had to know. Every test that copies memory repeats
the same steps: size, source, destination, then `CSR` with `CH_EN`, and
then a wait for the channel to finish. In the UVM bench these steps live
in a base sequence's tasks; a C driver has its own copy of them. Lab 04
writes them once, as **functions of the component that owns the
registers**, and every action calls them.

It also finishes a transfer two ways: by **polling** the channel's `CSR`
until `DONE`, and by **waiting for the interrupt**. For the second, the
model has an interrupt handler, `notify_irq`, that the bench calls when the
DMA's `inta` pin rises, and a **channel** that the handler puts a token in
and the waiting action takes it from.

What it shows: **a register sequence is written once, in PSS, and shared by
every action**, and an action can block until the hardware tells it to go
on.

## Before and after

Before, the sequence is a task of a UVM base sequence. After, it is a
function of `pss_top`.

::::{tab-set}

:::{tab-item} Before: UVM base sequence
```{literalinclude} ../../../platform/uvm/tests/wb_dma_base_seq.svh
:language: systemverilog
:start-at: "    virtual task program_channel(int ch"
:end-before: "        // Increment masks"
```

```{literalinclude} ../../../platform/uvm/tests/wb_dma_base_seq.svh
:language: systemverilog
:start-at: "    virtual task await_completion("
:end-before: "endclass"
```
:::

:::{tab-item} After: PSS functions
```{literalinclude} ../../../labs/04-sequences/pss/pss_top/actions/dma_seq.pss
:language: pss
:start-at: "    function void start_copy("
:end-before: "    // INT_SRC_A has one bit"
```
:::

:::{tab-item} The caller: an action
```{literalinclude} ../../../labs/04-sequences/pss/pss_top/actions/poll.pss
:language: pss
:start-at: "extend component pss_top {"
```
:::

::::

| | UVM base sequence | Lab 04 |
|---|---|---|
| The sequence is | a task of a sequence class | a function of `pss_top` |
| It is shared by | sequences that extend the base | every action in the model |
| Registers by | RAL name and `set`/`write` | name, value or struct |
| Waiting for the interrupt | a monitor event, or polling `INT_SRC` | `notify_irq` and a `channel_c` |
| On a C target | written again in C | compiled to C by pssc ([lab 13](../13-portability/index.md)) |

## The construct, explained

**Component functions.** A function declared in a component (here, by
`extend component pss_top`) has parameters, locals, statements and a return
value, and can reach the component's fields, such as `dma`. An action calls
it through its component handle: `comp.start_copy(...)`.
`start_copy` writes `sz`, `adr0` and `adr1` with `write_val`, then fills a
`wb_dma_csr_s` struct and writes `csr` in one access; `ine_done` comes from
its `irq` parameter. `poll_done` reads `csr` in a `while` loop until bit 11,
`DONE`, is set, and returns how many reads it took.

**Waiting for an event.** `channel_c<T, N>` from `sync_pkg` is a queue of
up to `N` values: `try_put` adds one without blocking, `get` takes one and
blocks while the queue is empty. Its use here is a one-token handshake:

```{literalinclude} ../../../labs/04-sequences/pss/pss_top/actions/dma_seq.pss
:language: pss
:lines: 63-72
```

```{literalinclude} ../../../labs/04-sequences/pss/pss_top/actions/irq.pss
:language: pss
:lines: 15-22
```

**The interrupt handler.** `notify_irq` is a function of the root
component, with a name the platform agrees on. The bench watches the
DMA's `inta` pin; while it is high, it calls the model's `notify_irq` beside
the action that is waiting, then waits two clocks and looks again
(`serve_irq` in `platform/uvm/tests/pss_run_vseq.svh`). The handler reads
`INT_SRC_A`, and if channel 1's bit is set, reads channel 1's `csr`: that
read clears the channel's interrupt, so the pin falls, and the handler
runs once per transfer. A model with no `notify_irq` is fine as long as
`inta` never rises.

In the PSS standard (LRM), see the chapter on functions (component
functions, procedural statements) and, for `channel_c`, the synchronization
package of the standard library.

## How the lab goes

1. Read `dma_seq.pss`: the three functions.
2. Run the `poll` case at `UVM_HIGH` and count the `csr` reads.
3. Run the `irq` case and follow the handler: pin, `notify_irq`, token.
4. Exercise: write `poll_done`'s loop.

```{mermaid}
flowchart LR
  poll["action poll"]:::pss
  irq["action irq"]:::pss
  seq["start_copy<br/>poll_done"]:::pss
  h["notify_irq"]:::pss
  ch["ch1_done<br/>channel_c"]:::pss
  bench["UVM bench<br/>serve_irq"]:::uvm
  dut["DMA<br/>registers, inta"]:::dut
  poll --> seq
  irq --> seq
  seq --> bench --> dut
  dut -- "inta" --> bench -- "calls" --> h
  h -- "try_put" --> ch -- "get" --> irq
  classDef pss fill:#d9ead3,stroke:#393
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

Both actions start the copy with the same function. `poll` then reads the
`CSR` itself; `irq` blocks in `get()` until the bench, seeing the pin, runs
the handler that puts the token.

## What you'll see

`rundir/lab04.cases.poll_0/sim.log`, the `csr` accesses:

```text
... @ 19500: reporter [PSS_IMP] W> regs.bank[1].csr 'h00000019
... @ 23500: reporter [PSS_IMP] W regs.bank[1].csr 'h00000019
... @ 27500: reporter [PSS_IMP] R regs.bank[1].csr 'h00000419
... @ 31500: reporter [PSS_IMP] R regs.bank[1].csr 'h00000419
... @ 35500: reporter [PSS_IMP] R regs.bank[1].csr 'h00000419
... @ 39500: reporter [PSS_IMP] R regs.bank[1].csr 'h00600818
PSSVM-MSG: seq: poll done after 4 CSR reads
```

The struct write is one write, `0x19`: `inc_src` (bit 4), `inc_dst` (3)
and `ch_en` (0). While the channel copies, reads show `busy` (bit 10,
`0x400`); the last shows `done` (bit 11, `0x800`), with `ch_en` cleared by
the hardware.

`rundir/lab04.cases.irq_1/sim.log`:

```text
PSSVM-MSG: seq: irq waiting
... @ 39600: ... [PSS_IRQ] inta high: calling notify_irq
PSSVM-MSG: seq: irq INT_SRC_A = 0x2
PSSVM-MSG: seq: irq woken
```

Nothing is read while the action waits. The pin rises when the copy ends,
the handler finds channel 1's bit, and the action goes on.

## What's still manual

The functions are called one after another from an `exec` block. Which
channel, which addresses and how many words are numbers the writer picks.
[Lab 05](../05-actions/index.md) makes the transfer an action with fields
the solver picks under constraints, so one action describes every legal
copy.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
