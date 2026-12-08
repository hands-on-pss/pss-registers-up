# Lab 02: Memory-mapped access: hands-on

## Goal

Read and write locations by address from PSS: two words of the bench's data
RAM and one register of the DMA, with the same two calls.
Why, and what an address space is: [the lab's description](index.md).

## What's manual now

A hand-written sequence uses the RAL for registers and the memory agent's
`poke`/`peek` for the RAMs, and writes each address into the sequence
([before and after](index.md#before-and-after)).

## The code

**The address space and its regions.**
`labs/02-mmio/pss/pss_top/actions/mem_rw.pss` adds to `pss_top` a
transparent address space, `sys_mem`, and two handles. `exec init_up` adds
two non-allocatable regions: `ram` at `0x0000_0000` (64 KB, the bench's two
data RAMs) and `regs` at `0x1000_0000` (the DMA's register block).

```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "import std_pkg"
:end-before: "    action mem_rw {"
```

**The action.** `mem_rw` writes and reads two RAM words, one in if0's RAM
and one in if1's (from `0x8000` up), then channel 0's `ADR0` register at
offset `0x28` in `regs`. Each address is
`make_handle_from_handle(<region>, <offset>)`.

```{literalinclude} ../../../labs/02-mmio/pss/pss_top/actions/mem_rw.pss
:language: pss
:start-at: "    action mem_rw {"
```

**The lab's build.** `labs/02-mmio/flow.yaml` is lab 01's with a different
action. The image exports `pss_top::mem_rw`, and the one case, `mem_rw`,
runs at `UVM_HIGH` (`verb:`) so that the bench prints each access.

```{literalinclude} ../../../labs/02-mmio/flow.yaml
:language: yaml
:start-at: "  - export: img"
:end-before: "  # The starting point"
```

**The bench side.** `wb_dma_pss_imp`, in
`platform/uvm/tests/pss_run_vseq.svh`, serves the model's `write32` and
`read32`. It decodes each address:

- the register base (`+wb_dma.pss_reg_base`, `0x1000_0000` by default) plus
  a register offset is a front-door RAL access: a Wishbone transaction on
  the host port;
- `0x0000..0xffff` is one of the two data RAMs (if0's below `0x8000`, if1's
  above), a backdoor `poke`/`peek` in zero time;
- any other address is a `UVM_ERROR`.

```{literalinclude} ../../../platform/uvm/tests/pss_run_vseq.svh
:language: systemverilog
:start-at: "    virtual task write32"
:end-before: "    virtual task read32"
```

## Run it

From the lab's folder:

```sh
cd labs/02-mmio
dfm run tests                   # the mem_rw case
dfm run tests --build dbg       # debug build, with waves
```

The case writes `rundir/lab02.cases.mem_rw_0/sim.log`; with `--build dbg`
it also writes `waves.fst` there. The run ends with the suite report:

```text
╭───────────────────────────── Tests (1/1 passed) ─────────────────────────────╮
│ all 1 passed                                                                 │
```

The action can also run without a simulator. pssc then models the address
space as plain memory, so the register is just a word. From the repository
root:

```sh
pssc run platform/pss/pss_top.pss \
    labs/02-mmio/pss/pss_top/actions/mem_rw.pss --root pss_top::mem_rw --seed 1
```

```text
mem_rw: ram[0x10] = 0xcafef00d
mem_rw: ram[0x8010] = 0x12345678
mem_rw: CH0 ADR0 = 0x1000
PASS pss_top::mem_rw seed=1
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab02.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/mem_rw.pss \
    --root pss_top --api --image rundir/lab02.img/pss_top.zbc \
    --export-action pss_top::mem_rw
```

It is lab 01's command with a different action file and export. The bench
is the same build: the image's API hash matches, because the bench's API is
generated from the platform's PSS only
([Build flow](../../design/flows.md)).

## What to observe

- **Each access in the UVM log.**

  ```sh
  grep -n "PSS_IMP\|PSSVM-MSG" rundir/lab02.cases.mem_rw_0/sim.log
  ```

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

  The RAM accesses (`MEM W`, `MEM R`) all happen at time 0: they are
  backdoor accesses. The register accesses have a start line (`W>`, `R>`)
  and an end line (`W`, `R`), and simulated time passes between them while
  the bus transaction runs. The bench reports `regs.bank[0].adr0`, the RAL
  name of offset `0x28`.

- **The bus in `waves.fst`** (`--build dbg`). On the host port in
  `hdl_top` (`h_adr`, `h_dat_w`, `h_dat_r`, `h_sel`) there are two
  transactions, the write and the read of `ADR0`. The RAM accesses do not
  appear on any bus.

- **The address map is the platform's.** The model knows only addresses.
  Change `0x1000_0000` in `init_up` and the case's `reg_base` (passed to
  the bench as `+wb_dma.pss_reg_base`) together, and the run is the same.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/02-mmio -o rundir/start/02-mmio
```

In the copy, the register part of `mem_rw` is replaced with
`// TODO: write 0x0000_1000 to channel 0's ADR0 register (offset 0x28 in regs), read it back, and print it`.
Write it with `write32`, `read32` and `make_handle_from_handle(comp.regs, ...)`
(`comp` is the component the action runs in, `pss_top`),
copy your `mem_rw.pss` over the lab's (or edit the lab's file directly),
and rerun `dfm run tests` in `labs/02-mmio`. Your answer is right when the
case passes and the log shows the `W>`/`W`/`R>`/`R` lines for
`regs.bank[0].adr0` and `PSSVM-MSG: mem_rw: CH0 ADR0 = 0x1000`.

## What's still manual

The model reaches a register by a number, `0x28`, copied by hand from the
register description. [Lab 03](../03-registers/index.md) generates the
register model from the same SystemRDL as the RTL and the RAL, and accesses
registers by name.
