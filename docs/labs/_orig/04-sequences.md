# Lab 04: Sequences as functions

## Goal

Put the register sequences a test repeats into functions of the component
that owns the registers, and finish a transfer two ways: by polling the
channel's `CSR` until `DONE`, and by waiting for the DMA's interrupt. The lab
introduces component functions (with parameters, locals, a `while` loop and a
return value), `channel_c` from `sync_pkg` to make an exec wait, and the
root's `notify_irq`, the function the bench calls when the interrupt pin
rises.

## What's manual now

Lab 03 wrote each register inside the action, in an order the writer had to
know. Every test that copies memory repeats the same steps (size, source,
destination, then `CSR` with `CH_EN`) and the same wait. In a UVM bench those
steps live in a sequence, and the wait is either a polling loop or an event
the interrupt monitor triggers; a C driver has its own copy of both. Here the
steps are written once, as PSS functions, and every action calls them.

## The code

- [labs/04-sequences/pss/pss_top/actions/dma_seq.pss](../../labs/04-sequences/pss/pss_top/actions/dma_seq.pss):
  extends `pss_top` with the register block (`dma`, as in lab 03), a
  `channel_c<bit, 1> ch1_done`, and three functions:
  - `start_copy(ch, src, dst, words, irq)` writes `bank[ch]`'s `sz`, `adr0`
    and `adr1`, then its `csr` from a `wb_dma_csr_s` struct with `inc_src`,
    `inc_dst`, `ch_en`, and `ine_done` set from `irq`.
  - `poll_done(ch)` reads `bank[ch].csr` until `DONE` (bit 11) is set and
    returns the number of reads.
  - `notify_irq()` reads `INT_SRC_A`; if channel 1's bit (`0x2`) is set it
    reads channel 1's `csr` (which clears its interrupt) and puts a token in
    `ch1_done`.
- [poll.pss](../../labs/04-sequences/pss/pss_top/actions/poll.pss): action
  `poll` calls `start_copy(1, 0x100, 0x200, 4, 0)` and then `poll_done(1)`.
- [irq.pss](../../labs/04-sequences/pss/pss_top/actions/irq.pss): action
  `irq` routes channel 1's interrupt to `inta` (`INT_MSK_A` = `0x2`), calls
  the same `start_copy` with `irq` = 1, and blocks in `comp.ch1_done.get()`.
- [labs/04-sequences/flow.yaml](../../labs/04-sequences/flow.yaml): two cases,
  `poll` (at `UVM_HIGH`, to show each access) and `irq` (at `UVM_MEDIUM`).
- Platform pieces: `pss_run_vseq`
  ([platform/uvm/tests/pss_run_vseq.svh](../../platform/uvm/tests/pss_run_vseq.svh),
  `serve_irq`) watches the DMA's `inta` pin. While it is high, it calls the
  model's `notify_irq` beside the action that is waiting, then waits two
  clocks and looks again. A model without `notify_irq` is fine as long as
  `inta` never rises.

## Run it

To run this lab on its own, from its folder:
`cd labs/04-sequences && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/04-sequences/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab04.tests -u log                 # both cases (C engine)
direnv exec . dfm run lab04.tests -u log -D engine=py    # the same on pssc's Python VM
direnv exec . dfm run lab04.tests -u log -D build=dbg    # debug build, with waves
```

The cases write `rundir/lab04.cases.poll_0/sim.log` and
`rundir/lab04.cases.irq_1/sim.log`.

These cases need the bench: `pssc run` without a simulator models the
registers as plain memory, so `DONE` is never set and `poll` would never
finish, and nothing raises an interrupt for `irq`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab04.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/04-sequences/pss/pss_top/actions/poll.pss \
    labs/04-sequences/pss/pss_top/actions/dma_seq.pss \
    labs/04-sequences/pss/pss_top/actions/irq.pss --root pss_top --api \
    --image rundir/lab04.img/pss_top.zbc --export-action pss_top::poll \
    --export-action pss_top::irq
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab04.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/04-sequences/rundir/lab04.img/`.

## What to observe

- **The poll count.**
  `grep -n "csr\|PSSVM-MSG" rundir/lab04.cases.poll_0/sim.log`:

  ```
  ... [PSS_IMP] W regs.bank[1].csr 'h00000019
  ... [PSS_IMP] R regs.bank[1].csr 'h00000419
  ... [PSS_IMP] R regs.bank[1].csr 'h00000419
  ... [PSS_IMP] R regs.bank[1].csr 'h00000419
  ... [PSS_IMP] R regs.bank[1].csr 'h00600818
  PSSVM-MSG: seq: poll done after 4 CSR reads
  ```

  The struct write is one write: `0x19` is `inc_src` (4), `inc_dst` (3) and
  `ch_en` (0). While the channel copies, reads show `busy` (bit 10, `0x400`);
  the last one shows `done` (bit 11, `0x800`) with `ch_en` cleared by the
  hardware. The count depends on how long the copy takes, not on the model.
- **The interrupt.**
  `grep -n "PSS_IRQ\|PSSVM-MSG" rundir/lab04.cases.irq_1/sim.log`:

  ```
  PSSVM-MSG: seq: irq waiting
  ... @ 39600: ... [PSS_IRQ] inta high: calling notify_irq
  PSSVM-MSG: seq: irq INT_SRC_A = 0x2
  PSSVM-MSG: seq: irq woken
  ```

  The exec stops in `get()` after `seq: irq waiting`; no register is read
  while it waits. When the copy ends, the DMA raises `inta`; the bench calls
  `notify_irq`, which finds channel 1's bit in `INT_SRC_A`, clears it with
  the `csr` read, and puts the token that lets the exec go on. The summary
  at the end of the log counts one `[PSS_IRQ]`: the read cleared the
  source, so the pin dropped and the handler ran once.
- **The pin in `waves.fst`** (`-D build=dbg`): `inta` in `hdl_top` rises at
  the end of the transfer and falls after the handler's `csr` read on the
  host port.
- **One function, two actions.** `poll` and `irq` both call `start_copy`;
  the only difference is `ine_done`. Change the copy (say, `words`) in one
  place, the function's caller, and the bus traffic of both cases follows.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/04-sequences -o rundir/start/04-sequences
```

In the copy, the body of `poll_done` is replaced with
`// TODO: read bank[ch].csr until DONE (bit 11, 0x800) is set, counting the reads in polls`.
Write it with `read_val()` and a `while` loop, copy your `dma_seq.pss` over
the lab's (or edit the lab's file directly), and rerun
`dfm run lab04.tests`. Your answer is right when both cases pass and the
`poll` log ends its `csr` reads with `'h00600818` followed by
`PSSVM-MSG: seq: poll done after 4 CSR reads`.

(Reading `csr` as a `wb_dma_csr_s` struct and testing `csr.done` would read
better, but pssc cannot yet return a struct through `bank[ch]` when `ch` is
known only at run time; with a constant index, as in `notify_irq`, it can.)

## What's still manual

The functions are called from `exec` blocks, one after another, in a single
action. Which channel, which addresses and how many words are numbers the
writer picks. Lab 05 makes the transfer an action with fields the solver
picks under constraints, so one action describes every legal copy.
