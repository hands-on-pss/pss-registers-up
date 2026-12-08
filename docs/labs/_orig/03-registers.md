# Lab 03: Registers by name

## Goal

Access the DMA's registers by name, from a register model generated from the
same SystemRDL as the RTL and the UVM RAL. The lab introduces the generated
package (`wb_dma_regs_pkg`), its wrapper that binds the register block to a
base address (`wb_dma_regs_pkg_top`), and the three access forms of a
register: the whole value (`write_val`/`read_val`), the fields as a struct
(`write`/`read`), and a register array indexed at run time (`bank[i]`).

## What's manual now

Lab 02 wrote channel 0's `ADR0` as "offset `0x28` in `regs`", a number copied
by hand from the register description. A hand-written UVM sequence uses the
RAL, which is generated, but a C driver or a second test bench would carry its
own copy of the map. In this lab the PSS model gets its map from the RDL too.

## The code

- [labs/03-registers/pss/pss_top/actions/regs.pss](../../labs/03-registers/pss/pss_top/actions/regs.pss):
  extends `pss_top` with `wb_dma_regs_wrapper_c dma`. The action `regs`
  writes and reads `dma.regs.bank[0].adr0` with `write_val`/`read_val`,
  writes `bank[0].sz` from a `wb_dma_sz_s` struct (`tot_sz`, `chk_sz`), does a
  read-modify-write of `bank[0].csr` through a `wb_dma_csr_s` struct, and
  writes `ADR0` of channels 1..3 in a loop over `bank[i + 1]`.
- [labs/03-registers/flow.yaml](../../labs/03-registers/flow.yaml): the lab's
  build. One case, `regs`, at `UVM_HIGH`.
- Platform pieces: the generated package comes from the `pss-regs` task in
  [platform/rdl/flow.yaml](../../platform/rdl/flow.yaml) (peakrdl-pss, from
  [wb_dma.rdl](../../platform/rdl/wb_dma.rdl)), and every lab image is built
  with it. The bench is the same as in lab 02: an address at
  `+wb_dma.pss_reg_base` (`0x1000_0000` by default) plus a register offset is
  a front-door RAL access on the host port.

## Run it

To run this lab on its own, from its folder:
`cd labs/03-registers && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/03-registers/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab03.tests -u log                 # the lab's case (C engine)
direnv exec . dfm run lab03.tests -u log -D engine=py    # the same on pssc's Python VM
direnv exec . dfm run lab03.tests -u log -D build=dbg    # debug build, with waves
```

The case writes `rundir/lab03.cases.regs_0/sim.log`.

Without a simulator (pssc models the registers as plain memory), after any
`dfm run` has generated the package:

```sh
R=rundir/platform.pss-regs
direnv exec . python -m pssc run $R/wb_dma_regs_pkg.pss $R/wb_dma_regs_pkg_top.pss \
    platform/pss/pss_top.pss labs/03-registers/pss/pss_top/actions/regs.pss \
    --root pss_top::regs --seed 1
```

```
regs: CH0 ADR0 = 0x1000
regs: CH0 SZ = 0x40010
regs: CH0 CSR prio=3 inc_src=1 inc_dst=1
regs: CH3 ADR0 = 0x4000
PASS pss_top::regs seed=1
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab03.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/03-registers/pss/pss_top/actions/regs.pss --root pss_top --api \
    --image rundir/lab03.img/pss_top.zbc --export-action pss_top::regs
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab03.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/03-registers/rundir/lab03.img/`.

## What to observe

- **The generated package.** Open `rundir/platform.pss-regs/`:
  - `wb_dma_regs_pkg.pss` has one packed struct per register layout (each
    field with its bit range and access from the RDL, as a comment), one
    `reg_c<struct, access, 32>` per register, and a `reg_group_c` for the
    block (`wb_dma_regs_c`) and for one channel (`wb_dma_ch_regs_c`). Each
    group's `get_offset_of_instance` and `get_offset_of_instance_array`
    hold the RDL offsets: `bank[i]` is at `0x20 + i*0x20`, `adr0` at `0x8`
    in its bank.
  - `wb_dma_regs_pkg_top.pss` has `wb_dma_regs_wrapper_c`: the block, bound
    in `init_up` to a region at `0x1000_0000` in its own transparent space.
    That base is the system's, not the registers', so it lives in a separate
    file.
- **Each access is one bus transaction at its RDL offset.**
  `grep -n "PSS_IMP\|PSSVM-MSG" rundir/lab03.cases.regs_0/sim.log`:

  ```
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

  The bench gets only an address and finds the RAL register at that offset,
  so a name in its log is the RDL's name for the address the model sent:
  the PSS name and the RAL name agree. The struct write of `sz` is one 32-bit
  write, `0x00040010` (`chk_sz`=4 in bits 24:16, `tot_sz`=16 in 11:0). The
  read-modify-write of `csr` is one read and one write; `0x6018` is `prio`=3
  (15:13), `inc_src` (4), `inc_dst` (3). The read back after it is `0x6818`:
  bit 11, `done`, is set by the hardware (`sw=r hw=w` in the struct comment).
- **The bus in `waves.fst`** (`-D build=dbg`): on the host port in `hdl_top`
  (`h_adr`, `h_dat_w`, `h_dat_r`), the low bits of `h_adr` are the RDL
  offset: `0x28` for `adr0`, `0x24` for `sz`, `0x20` for `csr`. (The bench
  removes the model's base, `0x1000_0000`, and the RAL map starts at 0.)
- **The base is a property of the system.** The case's `reg_base`
  (`+wb_dma.pss_reg_base`) must match the base in the wrapper. A model with
  two DMAs would bind two `wb_dma_regs_c` to two bases with `set_handle`,
  as the wrapper does for one.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/03-registers -o rundir/start/03-registers
```

In the copy, the last part of `regs` is replaced with
`// TODO: give channels 1..3 their own ADR0 (0x2000, 0x3000, 0x4000) with a loop over bank[i], and read channel 3's back`.
Write it with `repeat (i : 3) { ... }` and `comp.dma.regs.bank[...].adr0`,
copy your `regs.pss` over the lab's (or edit the lab's file directly), and
rerun `dfm run lab03.tests`. Your answer is right when the case passes, the
log shows `W>` lines for `regs.bank[1].adr0`, `bank[2]` and `bank[3]` with
`'h00002000`, `'h00003000` and `'h00004000`, and
`PSSVM-MSG: regs: CH3 ADR0 = 0x4000`.

## What's still manual

The action writes registers one by one, in an order the writer has to know.
Programming a channel (addresses, size, then `CSR` with `CH_EN`) and waiting
for it to finish is a sequence every test would repeat. Lab 04 puts those
sequences in PSS functions: one that polls for completion, and one that waits
for the interrupt.
