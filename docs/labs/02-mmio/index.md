# Lab 02: Memory-mapped access

## The point

A test has to reach two kinds of target: memory, where it puts data and
checks results, and the device's registers, which it programs. A UVM
sequence reaches them by two separate mechanisms, and each address is
written into the sequence. Lab 02 gives the model one way to name a
location: an **address space** with **regions** in it, and **handles** into
those regions. `write32` and `read32` take a handle, and the same two calls
reach both kinds of target.

What it shows: **the model names addresses; the platform decides what each
address is.** A write to RAM and a write to a register look the same in PSS.
The bench turns one into a backdoor poke and the other into a bus
transaction.

## Before and after

Before, the bench's sequences use the register model (RAL) for registers
and the memory agent's `poke`/`peek` for the data RAMs. These are two
interfaces, with two kinds of address: a register by its RAL name, a RAM
word by interface and offset.

::::{tab-set}

:::{tab-item} Before: RAL for registers
```{literalinclude} ../../../platform/uvm/tests/wb_dma_base_seq.svh
:language: systemverilog
:start-at: "virtual task program_channel"
:end-before: "        // Increment masks"
```
:::

:::{tab-item} Before: poke for memory
```{literalinclude} ../../../platform/uvm/env/wb_dma_mem_agent.svh
:language: systemverilog
:start-at: "virtual function void poke"
:end-before: "    // Clear n words"
```
:::

:::{tab-item} After: one address space
```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "extend component pss_top {"
```
:::

::::

| | UVM sequence | PSS action |
|---|---|---|
| A register | `regs.bank[0].adr0.write(...)` | `write32(<handle>, ...)` |
| A RAM word | `mem.poke(if_sel, adr, dat)` | `write32(<handle>, ...)` |
| The address map lives in | each sequence | the address space, set up once |
| What an address is | the sequence knows | the platform decides |

The lab still writes register offsets by hand (`0x28` for `ADR0`).
[Lab 03](../03-registers/index.md) replaces them with names.

## The construct, explained

An **address space** is a component that holds regions. This one is
*transparent*: a handle's address is the bus address, so the model and the
bench agree on the map without translation. The lab adds it, and two
handles, to `pss_top`:

```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "extend component pss_top {"
:end-before: "    exec init_up {"
```

The regions are added in `exec init_up`, which runs once when the
component tree is built, before any action. Each region is a
`transparent_addr_region_s` with an address and a size.
`add_nonallocatable_region` adds it and returns a handle to its start.
*Non-allocatable* means the model does not hand out pieces of it; it only
names fixed addresses inside it. ([Lab 10](../10-memory/index.md) uses
allocatable regions, where the model picks the address.)

```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "    exec init_up {"
:end-before: "    action mem_rw {"
```

An address inside a region is a handle made from the region's handle and an
offset, `make_handle_from_handle(<region>, <offset>)`. `write32` and
`read32`, from `addr_reg_pkg`, take such a handle. The action writes and
reads two RAM words, one in each of the bench's two RAMs, then channel 0's
`ADR0` register:

```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "    action mem_rw {"
:end-before: "            // EXERCISE-END"
:emphasize-lines: 6-7, 14-15
```

`action`, `exec body` and `message()` are from
[Lab 01](../01-hello/index.md). `comp` is the component the action runs
in, here `pss_top`, so `comp.ram` and `comp.regs` are its handles. In the PSS standard (LRM), see the chapter
on address spaces (`addr_reg_pkg`: address spaces, regions, handles and the
read/write functions).

## How the lab goes

1. Read `mem_rw.pss`: the address space, its two regions, and the action.
2. Run the `mem_rw` case. It runs at `UVM_HIGH`, so the bench prints each
   access.
3. In the log, compare the RAM accesses (zero time) with the register
   accesses (bus transactions).
4. Exercise: write the register part of the action yourself.

```{mermaid}
flowchart LR
  act["mem_rw<br/>write32 / read32"]:::pss
  imp["bench: wb_dma_pss_imp<br/>decode the address"]:::uvm
  ram["data RAMs<br/>0x0000_0000..0xffff<br/>poke / peek, zero time"]:::dut
  reg["DMA registers<br/>0x1000_0000 + offset<br/>RAL front door, Wishbone"]:::dut
  act --> imp
  imp -->|RAM address| ram
  imp -->|register address| reg
  classDef pss fill:#d9ead3,stroke:#393
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

Green is PSS you write, blue is the bench, red is the design and its
memories. The model sends every access the same way; the bench sends each
one to the right place.

## What you'll see

The case's log, `rundir/lab02.cases.mem_rw_0/sim.log`, has one line per
access (`PSS_IMP`) and the action's messages:

```text
... @ 0: reporter [PSS_IMP] MEM W 'h00000010 'hcafef00d
... @ 0: reporter [PSS_IMP] MEM W 'h00008010 'h12345678
... @ 0: reporter [PSS_IMP] MEM R 'h00000010 'hcafef00d
PSSVM-MSG: mem_rw: ram[0x10] = 0xcafef00d
... @ 0: reporter [PSS_IMP] MEM R 'h00008010 'h12345678
PSSVM-MSG: mem_rw: ram[0x8010] = 0x12345678
... @ 0: reporter [PSS_IMP] W> regs.bank[0].adr0 'h00001000
... @ 11500: reporter [PSS_IMP] W regs.bank[0].adr0 'h00001000
... @ 11500: reporter [PSS_IMP] R> regs.bank[0].adr0
... @ 15500: reporter [PSS_IMP] R regs.bank[0].adr0 'h00001000
PSSVM-MSG: mem_rw: CH0 ADR0 = 0x1000
```

The RAM accesses all happen at time 0: they are backdoor accesses. The
register accesses have a start line (`W>`, `R>`) and an end line (`W`,
`R`), and simulated time passes between them while the Wishbone
transaction runs. The bench found the register from its address: it
reports `regs.bank[0].adr0`, the RAL name of offset `0x28`. The PSS was the
same for both.

## What's still manual

The model reaches a register by a number, `0x28`, copied by hand from the
register description. [Lab 03](../03-registers/index.md) generates the
register model from the same SystemRDL as the RTL and the RAL, and accesses
registers by name.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
