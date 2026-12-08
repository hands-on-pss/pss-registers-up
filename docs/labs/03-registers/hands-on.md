# Lab 03: Registers by name: hands-on

## Goal

Access the DMA's registers by name, from a register model generated from
the same SystemRDL as the bench's RAL, in three forms: the whole value, the
fields as a struct, and a register array indexed at run time.
Why, and what the generated model is: [the lab's description](index.md).

## What's manual now

Lab 02 wrote channel 0's `ADR0` as "offset `0x28` in `regs`", a number
copied by hand ([before and after](index.md#before-and-after)).

## The code

**The generated packages.** `rundir/platform.pss-regs/` (made by the
platform's `pss-regs` task, `peakrdl pss` over `platform/rdl/`):

- `wb_dma_regs_pkg.pss`: one packed struct per register (each field with
  its bit range and access from the RDL, as a comment), one
  `reg_c<struct, access, 32>` per register, and a `reg_group_c` for one
  channel (`wb_dma_ch_regs_c`) and for the block (`wb_dma_regs_c`). The
  groups' `get_offset_of_instance` and `get_offset_of_instance_array` hold
  the RDL offsets: `bank[i]` is at `0x20 + i*0x20`, `adr0` at `0x8` in its
  bank.
- `wb_dma_regs_pkg_top.pss`: `wb_dma_regs_wrapper_c`, the block bound in
  `init_up` to a region at `0x1000_0000` in its own transparent space.

**The lab's action.** `labs/03-registers/pss/pss_top/actions/regs.pss`
adds `wb_dma_regs_wrapper_c dma` to `pss_top`. The action `regs` writes and
reads `bank[0].adr0` with `write_val`/`read_val`, writes `bank[0].sz` from
a `wb_dma_sz_s` struct, does a read-modify-write of `bank[0].csr` through a
`wb_dma_csr_s` struct, and writes `ADR0` of channels 1–3 in a loop.

```{literalinclude} ../../../labs/03-registers/pss/pss_top/actions/regs.pss
:language: pss
:start-at: "import std_pkg"
```

**The lab's build.** `labs/03-registers/flow.yaml`: as lab 02's, with the
action `regs` and one case, `regs`, at `UVM_HIGH`. Every lab's image is
built with the generated register packages; this is the first lab that
uses them.

**The bench side.** The same as in lab 02: an address at the register base
plus a register offset is a front-door RAL access on the host port, and
the bench logs it by its RAL name.

## Run it

From the lab's folder:

```sh
cd labs/03-registers
dfm run tests                   # the regs case
dfm run tests --build dbg       # debug build, with waves
```

The case writes `rundir/lab03.cases.regs_0/sim.log`; with `--build dbg` it
also writes `waves.fst` there. The run ends with the suite report:

```text
╭───────────────────────────── Tests (1/1 passed) ─────────────────────────────╮
│ all 1 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab03.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/regs.pss \
    --root pss_top --api --image rundir/lab03.img/pss_top.zbc \
    --export-action pss_top::regs
```

The build is lab 02's command with a different action. The first two
inputs, the generated register packages, were in every lab's build; this
lab is the first to import them.

## What to observe

- **The generated package.** Open
  `rundir/platform.pss-regs/wb_dma_regs_pkg.pss` and find `wb_dma_sz_s`
  and `wb_dma_ch_regs_c`. Compare them with `reg wb_dma_sz` in
  `platform/rdl/wb_dma_ch_regs.rdl`: the same fields, at the same bits.

- **Each access is one bus transaction at its RDL offset.**

  ```sh
  grep -n "PSS_IMP\|PSSVM-MSG" rundir/lab03.cases.regs_0/sim.log
  ```

  ```text
  ... @ 0: reporter [PSS_IMP] W> regs.bank[0].adr0 'h00001000
  ... @ 11500: reporter [PSS_IMP] W regs.bank[0].adr0 'h00001000
  ... @ 11500: reporter [PSS_IMP] R> regs.bank[0].adr0
  ... @ 15500: reporter [PSS_IMP] R regs.bank[0].adr0 'h00001000
  PSSVM-MSG: regs: CH0 ADR0 = 0x1000
  ... @ 15500: reporter [PSS_IMP] W> regs.bank[0].sz 'h00040010
  ...
  ... @ 23500: reporter [PSS_IMP] R> regs.bank[0].csr
  ... @ 27500: reporter [PSS_IMP] R regs.bank[0].csr 'h00000000
  ... @ 27500: reporter [PSS_IMP] W> regs.bank[0].csr 'h00006018
  ...
  ... @ 35500: reporter [PSS_IMP] W> regs.bank[1].adr0 'h00002000
  ... @ 39500: reporter [PSS_IMP] W> regs.bank[2].adr0 'h00003000
  ... @ 43500: reporter [PSS_IMP] W> regs.bank[3].adr0 'h00004000
  ```

  The bench gets only an address and finds the RAL register at that
  offset, so the name in its log is the RDL's name for the address the
  model sent. `sz` is `0x00040010` (`chk_sz`=4 in bits 24:16, `tot_sz`=16
  in 11:0); `csr` is written as `0x6018` (`prio`=3, `inc_src`, `inc_dst`)
  and reads back `0x6818`, with bit 11, `done`, set by the hardware
  (`sw=r hw=w` in the struct's comment).

- **The bus in `waves.fst`** (`--build dbg`). On the host port in
  `hdl_top` (`h_adr`, `h_dat_w`, `h_dat_r`), the low bits of `h_adr` are
  the RDL offset: `0x28` for `adr0`, `0x24` for `sz`, `0x20` for `csr`.

- **The base is a property of the system.** The case's `reg_base`
  (`+wb_dma.pss_reg_base`) must match the base in the wrapper. A model
  with two DMAs would bind two `wb_dma_regs_c` to two bases with
  `set_handle`, as the wrapper does for one ([lab 14](../14-system/index.md)).

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/03-registers -o rundir/start/03-registers
```

In the copy, the last part of `regs` is replaced with
`// TODO: give channels 1..3 their own ADR0 (0x2000, 0x3000, 0x4000) with a loop over bank[i], and read channel 3's back`.
Write it with `repeat (i : 3) { ... }` (runs the body three times, with `i` = 0, 1, 2) and `comp.dma.regs.bank[...].adr0`,
copy your `regs.pss` over the lab's (or edit the lab's file directly), and
rerun `dfm run tests` in `labs/03-registers`. Your answer is right when the
case passes, the log shows `W>` lines for `regs.bank[1].adr0`, `bank[2]`
and `bank[3]` with `'h00002000`, `'h00003000` and `'h00004000`, and
`PSSVM-MSG: regs: CH3 ADR0 = 0x4000`.

## What's still manual

The action writes registers one by one, in an order the writer has to
know. Programming a channel (addresses, size, then `CSR` with `CH_EN`) and
waiting for it to finish is a sequence every test would repeat.
[Lab 04](../04-sequences/index.md) puts those sequences in PSS functions:
one that polls for completion, and one that waits for the interrupt.
