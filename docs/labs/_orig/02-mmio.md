# Lab 02: Memory-mapped access

## Goal

Read and write locations by address from PSS. The lab introduces an address
space (`transparent_addr_space_c`), regions added to it at fixed addresses,
handles into those regions, and the `write32`/`read32` functions from
`addr_reg_pkg`. The same two calls reach two kinds of target: the bench's
data RAM, and a register of the DMA device.

## What's manual now

A hand-written sequence reaches memory and registers by two separate
mechanisms: the RAL (`regs.<reg>.write(...)`) for registers, and the memory
agent's `peek`/`poke` for the RAMs. See
[wb_dma_sw_copy_seq.svh](../../platform/uvm/tests/wb_dma_sw_copy_seq.svh).
Each address is written into the sequence. In this lab the model names
addresses through its address space, and the platform decides what each
address is.

## The code

- [labs/02-mmio/pss/pss_top/actions/mem_rw.pss](../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss):
  extends `pss_top` with an address space, `sys_mem`, and two handles. In
  `exec init_up` it adds two non-allocatable regions: `ram` at
  `0x0000_0000` (64 KB) and `regs` at `0x1000_0000` (the DMA's register
  block). The action `mem_rw` writes and reads two RAM words, then
  channel 0's `ADR0` register at offset `0x28` in `regs`. Each address is
  built with `make_handle_from_handle(<region>, <offset>)`.
- [labs/02-mmio/flow.yaml](../../labs/02-mmio/flow.yaml): the lab's build.
  It has one case, `mem_rw`, which runs at `UVM_HIGH` so that the bench
  prints each access.
- Platform pieces: `wb_dma_pss_imp` in
  [pss_run_vseq.svh](../../platform/uvm/tests/pss_run_vseq.svh) serves the
  model's `write32`/`read32`. An address at the register base
  (`+wb_dma.pss_reg_base`, `0x1000_0000` by default) plus a register offset is
  a front-door RAL access, so it is a Wishbone transaction on the host port.
  An address in `0x0000..0xffff` is one of the two data RAMs (if0's below
  `0x8000`, if1's above), accessed through the backdoor in zero time. Any
  other address is a `UVM_ERROR`.

## Run it

To run this lab on its own, from its folder:
`cd labs/02-mmio && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/02-mmio/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab02.tests -u log                 # the lab's case (C engine)
direnv exec . dfm run lab02.tests -u log -D engine=py    # the same on pssc's Python VM
direnv exec . dfm run lab02.tests -u log -D build=dbg    # debug build, with waves
```

The case writes `rundir/lab02.cases.mem_rw_0/sim.log`, and
with `-D build=dbg` also `waves.fst`.

To run the action without a simulator (pssc models the address space as
plain memory):

```sh
direnv exec . python -m pssc run platform/pss/pss_top.pss \
    labs/02-mmio/pss/pss_top/actions/mem_rw.pss --root pss_top::mem_rw --seed 1
```

```
mem_rw: ram[0x10] = 0xcafef00d
mem_rw: ram[0x8010] = 0x12345678
mem_rw: CH0 ADR0 = 0x1000
PASS pss_top::mem_rw seed=1
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab02.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/02-mmio/pss/pss_top/actions/mem_rw.pss --root pss_top --api \
    --image rundir/lab02.img/pss_top.zbc --export-action pss_top::mem_rw
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab02.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/02-mmio/rundir/lab02.img/`.

## What to observe

- **Each access in the UVM log.**
  `grep -n "PSS_IMP\|PSSVM-MSG" rundir/lab02.cases.mem_rw_0/sim.log`:

  ```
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

  The RAM accesses (`MEM W`/`MEM R`) all happen at time 0: they are backdoor
  accesses. The register accesses have a start line (`W>`, `R>`) and an end
  line (`W`, `R`), and simulated time passes between them while the bus
  transaction runs. The bench found the register by its offset: it reports
  `regs.bank[0].adr0`, the RAL name of offset `0x28`.
- **The bus in `waves.fst`** (`-D build=dbg`). On the host port in
  `hdl_top` (`h_adr`, `h_dat_w`, `h_dat_r`, `h_sel`) there are two
  transactions, the write and the read of `ADR0`. The RAM accesses do not
  appear on any bus.
- **The address map is the platform's.** The model knows only addresses.
  Change `0x1000_0000` in `init_up` and the case's `reg_base` together, and
  the run is the same.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/02-mmio -o rundir/start/02-mmio
```

In the copy, the register part of `mem_rw` is replaced with
`// TODO: write 0x0000_1000 to channel 0's ADR0 register (offset 0x28 in regs), read it back, and print it`.
Write it with `write32`, `read32` and `make_handle_from_handle(comp.regs, ...)`,
copy your `mem_rw.pss` over the lab's (or edit the lab's file directly), and
rerun `dfm run lab02.tests`. Your answer is right when the case passes and the
log shows the `W>`/`W`/`R>`/`R` lines for `regs.bank[0].adr0` and
`PSSVM-MSG: mem_rw: CH0 ADR0 = 0x1000`.

## What's still manual

The model reaches a register by a number, `0x28`, that was copied by hand
from the register description. Lab 03 generates the register model from the
same SystemRDL as the RTL and the RAL, and accesses registers by name.
