# Lab 10: Memory

## The point

In [lab 09](../09-state/index.md) each channel copied a fixed block:
`0x100 * ch` to `0x1000 + 0x100 * ch`. Someone chose those numbers so
that four channels would not overlap. Lab 10 describes the bench's two
data RAMs once, as an **address space**, and each transfer **claims** a
source and a destination buffer from it. An **address trait** on each
region says which DMA port reaches it.

What it shows: **the tool chooses each buffer's address: in the right
RAM, aligned, and never overlapping another buffer in use at the same
time.**

## Before and after

Before, the addresses are numbers in the transfer's body. After, the
transfer says how much memory it needs and on which port, and the solver
places it.

::::{tab-set}

:::{tab-item} Before: lab 09's fixed blocks
```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 26-27
```
:::

:::{tab-item} After: the address space
```{literalinclude} ../../../labs/10-memory/pss/pss_top/actions/mem.pss
:language: pss
:lines: 29-44
```
:::

:::{tab-item} After: xfer claims its buffers
```{literalinclude} ../../../labs/10-memory/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 22-35
```
:::

:::{tab-item} After: the scenario
```{literalinclude} ../../../labs/10-memory/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 25-36
```
:::

::::

In a UVM bench the same job is a memory allocator the test writer builds
or borrows, or hard-coded addresses in each sequence. A sketch with
`uvm_mem_mam` (the bench in `platform/uvm/` has no such code):

```systemverilog
uvm_mem_mam      mam0, mam1;     // one manager per RAM, in the env
uvm_mem_region   src, dst;
...
src = mam0.request_region(words * 4);   // in each sequence
dst = mam1.request_region(words * 4);
... program the channel with src.get_start_offset() ...
mam0.release_region(src);               // and after its interrupt
mam1.release_region(dst);
```

| | UVM | Lab 10 |
|---|---|---|
| The memory | a `uvm_mem_mam` per RAM, or a table by hand | `transparent_addr_space_c<mem_trait_s> mem;` with two regions |
| Which RAM a buffer is in | the sequence picks the manager | `src_buf.trait.port == src_sel;` |
| Size and alignment | arguments to `request_region` | `src_buf.size == words * 4; src_buf.alignment == 4;` |
| Buffers in use at once don't overlap | if every sequence requests and releases | the solver places claims live at the same time apart |
| Giving the memory back | `release_region`, by hand | the claim ends with its action |

## The construct, explained

**Address spaces and regions.** `transparent_addr_space_c<T>` is a
component from the standard library (`addr_reg_pkg`) that holds memory
the tool can allocate from. `add_region` adds a block of it, with an
address, a size and a trait. "Transparent" means the claims' addresses
are known when the scenario is solved, so constraints can use them.

**Traits.** `struct mem_trait_s : addr_trait_s { rand bit port; }` is
the property that sets regions apart. Here `m0` (0x0000..0x7fff) has
`port = 0` and `m1` (0x8000..0xffff) has `port = 1`, the map the bench
uses ([lab 02](../02-mmio/index.md)).

**Claims.** `rand transparent_addr_claim_s<mem_trait_s> src_buf;` in an
action asks for memory. Constraints on the claim's `size`, `alignment`
and `trait` say how much, how aligned and from which region. A claim is
live for as long as its action runs; the solver never lets two live
claims overlap.

**From claim to address.** In the body, `make_handle_from_claim` turns a
claim into an address handle; `addr_value(h)` is its address, and
`write32`, `read32` and `write_struct` read and write memory through it.
The DMA sees each RAM at 0 on its own port, so `dma_addr(h)` masks the
model address with `0x7fff`.

**Descriptors are claims too.** The DMA can follow a list of 16-byte
descriptors in memory. `list_xfer` claims three of them, 16-aligned and
on port 0 (the engine fetches descriptors through if0), and links each to
the next by the address the solver chose for it.

In the PSS standard (LRM), see the chapter on address spaces in the
standard library: `transparent_addr_space_c`, `add_region`, address
claims and traits, address handles, and `write_struct`.

## How the lab goes

1. Read `mem.pss`: the trait, the address space and its two regions.
2. Read `xfer` in `xfer.pss`: the two claims and their constraints.
3. Run the `claims` case: eight buffers in if0's RAM, none overlapping.
4. Run the `traits` case: buffers placed by port.
5. Run the `desc_list` case: a descriptor list at solver-chosen addresses.
6. Exercise: write the third transfer in `traits`, all in if1's RAM.

```{mermaid}
flowchart LR
  mem["mem.pss<br/>addr space mem<br/>m0: port 0, m1: port 1"]:::pss
  xfer["xfer.pss, desc.pss<br/>claims: size, alignment,<br/>trait.port"]:::pss
  scen["scenarios.pss<br/>claims, traits, desc_list"]:::pss
  img["pssc build<br/>the solver places claims"]:::gen
  bench["UVM bench"]:::uvm
  dut["DMA<br/>if0 RAM, if1 RAM"]:::dut
  mem --> xfer --> scen --> img --> bench --> dut
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The address space and its two regions sit in `mem.pss`; transfers and descriptors claim memory from it, and the solver places each claim before the bench runs it against the two RAMs.

## What you'll see

`rundir/lab10.cases.traits_1/sim.log`, seed 1:

```text
PSSVM-MSG: xfer 1: ch2 words=7 src=0x5be0 (if0) dst=0xcf18 (if1)
PSSVM-MSG: xfer 2: ch1 words=4 src=0x8888 (if1) dst=0x7900 (if0)
PSSVM-MSG: xfer 3: ch3 words=15 src=0x9d14 (if1) dst=0xfa04 (if1)
PSSVM-MSG: xfer 2: ch1 checked bad=0
PSSVM-MSG: xfer 1: ch2 checked bad=0
PSSVM-MSG: xfer 3: ch3 checked bad=0
```

Every buffer on if1 is at 0x8000 or above, in if1's RAM, and every
transfer checks `bad=0`. The scenario wrote no address: it set the ports,
and the solver did the rest.

## What's still manual

The test still fills each source buffer and checks each destination in
the transfer's own body. A transfer that should copy data another action
produced cannot say so: the scenario would have to put the two in order
and pass the address along. [Lab 11](../11-buffers/index.md) makes the
buffer a flow object that one action outputs and another inputs, and the
tool infers the producer.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
