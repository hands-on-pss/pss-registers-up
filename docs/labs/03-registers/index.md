# Lab 03: Registers by name

## The point

[Lab 02](../02-mmio/index.md) wrote channel 0's `ADR0` as "offset `0x28` in
the register block", a number copied by hand from the register
description. The bench's UVM RAL does not have this problem: it is
generated from the DMA's SystemRDL. Lab 03 gives the PSS model the same: a
**register model generated from the SystemRDL**, in which each register is
a `reg_c` with a name, an offset and a struct of its fields.

What it shows: **one register description feeds the RAL and the PSS
model.** The model and the bench cannot disagree about where a register
is, or where its fields are.

## Before and after

Before, the model knows an address. After, it knows a name, and the fields
inside it.

::::{tab-set}

:::{tab-item} Before: lab 02, by offset
```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "            write32(make_handle_from_handle(comp.regs, 0x28)"
:end-before: "            // EXERCISE-END"
```
:::

:::{tab-item} After: lab 03, by name
```{literalinclude} ../../../labs/03-registers/pss/pss_top/actions/regs.pss
:language: pss
:start-at: "            comp.dma.regs.bank[0].adr0.write_val"
:end-before: "            // 2. A register"
```
:::

:::{tab-item} The source: SystemRDL
```{literalinclude} ../../../platform/rdl/wb_dma_ch_regs.rdl
:language: text
:start-at: "reg wb_dma_sz {"
:end-before: "    // 31:25 RESERVED"
```
:::

::::

| | Lab 02 | Lab 03 |
|---|---|---|
| A register is | an offset, `0x28` | a name, `bank[0].adr0` |
| Its fields are | bits you pack by hand | a struct, `wb_dma_sz_s` |
| The map comes from | the test writer | the SystemRDL, via `peakrdl pss` |
| If the RDL changes | the PSS is silently wrong | the model is regenerated |

## The construct, explained

The platform runs `peakrdl pss` on `platform/rdl/` and passes its output to
every lab's image. It makes two packages, in `rundir/platform.pss-regs/`.

**`wb_dma_regs_pkg`** has, for each register, a packed struct of its fields
(with the RDL's bit range and access as a comment) and a `reg_c` component
over that struct:

```pss
// wb_dma_regs.bank[].sz
struct wb_dma_sz_s : packed_s<LITTLE_ENDIAN> {
    bit[12] tot_sz; // [11:0] sw=rw hw=r
    bit[4] rsvd_12; // [15:12] reserved
    bit[9] chk_sz; // [24:16] sw=rw hw=r
}
pure component wb_dma_sz_c : reg_c<wb_dma_sz_s, READWRITE, 32> {}
```

The registers are grouped in `reg_group_c` components: one channel's bank
(`wb_dma_ch_regs_c`, with `sz`, `adr0`, ...) and the whole block
(`wb_dma_regs_c`, with the array `bank[4]`). Each group knows the offsets
of its members from the RDL:

```pss
pure function bit[64] get_offset_of_instance_array(string name, int index) {
    match (name) {
        ["bank"]: return 0x20 + index*0x20;
        default: return -1;
    }
}
```

**`wb_dma_regs_pkg_top`** binds the block to an address. Its
`wb_dma_regs_wrapper_c` adds a region at `0x1000_0000` to its own
transparent address space (as in [lab 02](../02-mmio/index.md)) and gives
the block its handle with `set_handle`. The base is the system's, not the
registers', so it is kept apart from the generated register types.

The lab instantiates the wrapper in `pss_top`:

```{literalinclude} ../../../labs/03-registers/pss/pss_top/actions/regs.pss
:language: pss
:lines: 18-25
```

A `reg_c` has three ways in:

- **the whole value**: `write_val(v)` and `read_val()`;
- **the fields**: `write(s)` and `read()` take and return the register's
  struct, packed into one 32-bit access;
- **an array index at run time**: `bank[i]` picks a channel, and the offset
  is computed from the RDL's stride.

```{literalinclude} ../../../labs/03-registers/pss/pss_top/actions/regs.pss
:language: pss
:start-at: "            // 2. A register"
:end-before: "            // EXERCISE-END"
```

In the PSS standard (LRM), see the chapter on registers (`addr_reg_pkg`:
`reg_c`, `reg_group_c`, and the register access functions). `repeat` is in
the chapter on procedural constructs (exec blocks).

## How the lab goes

1. Read the generated packages in `rundir/platform.pss-regs/` and find
   `bank[0].adr0`'s offset.
2. Read `regs.pss`: one access in each of the three forms.
3. Run the `regs` case at `UVM_HIGH` and match each access in the log to
   its RDL name and value.
4. Exercise: write the loop over channels 1–3.

```{mermaid}
flowchart LR
  rdl["platform/rdl/*.rdl"]:::src
  ral["peakrdl uvm<br/>wb_dma_ral_pkg"]:::gen
  pss["peakrdl pss<br/>wb_dma_regs_pkg(_top)"]:::gen
  lab["regs.pss"]:::pss
  img["pss_top.zbc"]:::gen
  bench["UVM bench<br/>RAL by offset"]:::uvm
  dut["DMA registers"]:::dut
  rdl --> ral --> bench
  rdl --> pss --> img
  lab --> img --> bench --> dut
  classDef src fill:#eeeeee,stroke:#666
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

Grey is the register description, yellow is generated from it. The model
sends an address; the bench finds the RAL register at that address. Both
maps come from the same RDL, so the names agree.

## What you'll see

`rundir/lab03.cases.regs_0/sim.log`, the `sz` and `csr` part:

```text
... @ 15500: reporter [PSS_IMP] W> regs.bank[0].sz 'h00040010
... @ 19500: reporter [PSS_IMP] W regs.bank[0].sz 'h00040010
... @ 19500: reporter [PSS_IMP] R> regs.bank[0].sz
... @ 23500: reporter [PSS_IMP] R regs.bank[0].sz 'h00040010
PSSVM-MSG: regs: CH0 SZ = 0x40010
... @ 23500: reporter [PSS_IMP] R> regs.bank[0].csr
... @ 27500: reporter [PSS_IMP] R regs.bank[0].csr 'h00000000
... @ 27500: reporter [PSS_IMP] W> regs.bank[0].csr 'h00006018
... @ 31500: reporter [PSS_IMP] W regs.bank[0].csr 'h00006018
... @ 31500: reporter [PSS_IMP] R> regs.bank[0].csr
... @ 35500: reporter [PSS_IMP] R regs.bank[0].csr 'h00006818
PSSVM-MSG: regs: CH0 CSR prio=3 inc_src=1 inc_dst=1
```

The bench received only addresses, and named each one by its RAL register:
the PSS name and the RAL name agree. The struct write of `sz` is one 32-bit
write, `0x00040010`: `chk_sz`=4 in bits 24:16, `tot_sz`=16 in 11:0. The
read-modify-write of `csr` is one read and one write; `0x6018` is `prio`=3
(bits 15:13), `inc_src` (4) and `inc_dst` (3). The read after it is
`0x6818`: bit 11, `done`, is set by the hardware.

## What's still manual

The action writes registers one by one, in an order the writer has to
know. Programming a channel and waiting for it to finish is a sequence
every test would repeat. [Lab 04](../04-sequences/index.md) puts those
sequences in PSS functions.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
