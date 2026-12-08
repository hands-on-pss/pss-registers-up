# Lab 04: Sequences as functions: hands-on

## Goal

Put the register sequences a test repeats into functions of `pss_top`,
and finish a transfer two ways: by polling the channel's `CSR` until
`DONE`, and by waiting for the DMA's interrupt through a handler the bench
calls. Why, and what the constructs are:
[the lab's description](index.md).

## What's manual now

Lab 03 wrote each register inside the action. Programming a channel and
waiting for it is a sequence every test repeats; in the UVM bench it lives
in a base sequence's tasks ([before and after](index.md#before-and-after)).

## The code

**The functions.** `labs/04-sequences/pss/pss_top/actions/dma_seq.pss`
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

```{literalinclude} ../../../labs/04-sequences/pss/pss_top/actions/dma_seq.pss
:language: pss
:start-at: "extend component pss_top {"
```

**The actions.** `poll.pss`: `poll` calls `start_copy(1, 0x100, 0x200, 4, 0)`
and then `poll_done(1)`. `irq.pss`: `irq` routes channel 1's interrupt to
`inta` (`INT_MSK_A` = `0x2`), calls the same `start_copy` with `irq` = 1,
and blocks in `comp.ch1_done.get()`.

```{literalinclude} ../../../labs/04-sequences/pss/pss_top/actions/irq.pss
:language: pss
:start-at: "extend component pss_top {"
```

**The lab's build.** `labs/04-sequences/flow.yaml`: the image exports both
actions, and there are two cases, `poll` (at `UVM_HIGH`, to show each
access) and `irq` (at `UVM_MEDIUM`).

**The bench side.** `serve_irq` in `platform/uvm/tests/pss_run_vseq.svh`
watches the DMA's `inta` pin. While it is high, it calls the model's
`notify_irq` beside the action that is waiting, then waits two clocks and
looks again. A model without `notify_irq` is fine as long as `inta` never
rises.

## Run it

From the lab's folder:

```sh
cd labs/04-sequences
dfm run tests                   # both cases
dfm run tests --build dbg       # debug build, with waves
```

The cases write `rundir/lab04.cases.poll_0/sim.log` and
`rundir/lab04.cases.irq_1/sim.log`. The run ends with the suite report:

```text
╭───────────────────────────── Tests (2/2 passed) ─────────────────────────────╮
│ all 2 passed                                                                 │
```

These cases need the bench: `pssc run` without a simulator models the
registers as plain memory, so `DONE` is never set and `poll` would never
finish, and nothing raises an interrupt for `irq`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab04.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/poll.pss \
    pss/pss_top/actions/dma_seq.pss pss/pss_top/actions/irq.pss \
    --root pss_top --api --image rundir/lab04.img/pss_top.zbc \
    --export-action pss_top::poll --export-action pss_top::irq
```

The build is lab 03's command with this lab's three files and two
exported actions. Functions need no flag: `start_copy`, `poll_done` and
`notify_irq` are part of `pss_top`, and the image carries them with it.
The bench finds `notify_irq` by name when the pin rises.

## What to observe

- **The poll count.**

  ```sh
  grep -n "csr\|PSSVM-MSG" rundir/lab04.cases.poll_0/sim.log
  ```

  ```text
  ... @ 19500: reporter [PSS_IMP] W> regs.bank[1].csr 'h00000019
  ... @ 23500: reporter [PSS_IMP] W regs.bank[1].csr 'h00000019
  ... @ 27500: reporter [PSS_IMP] R regs.bank[1].csr 'h00000419
  ... @ 31500: reporter [PSS_IMP] R regs.bank[1].csr 'h00000419
  ... @ 35500: reporter [PSS_IMP] R regs.bank[1].csr 'h00000419
  ... @ 39500: reporter [PSS_IMP] R regs.bank[1].csr 'h00600818
  PSSVM-MSG: seq: poll done after 4 CSR reads
  ```

  (The bench also logs each access as a `[RegModel]` line and a `R>`
  request line; they are left out here.) The struct write is one write:
  `0x19` is `inc_src` (bit 4), `inc_dst` (3) and `ch_en` (0). While the
  channel copies, reads show `busy` (bit 10, `0x400`); the last one shows
  `done` (bit 11, `0x800`) with `ch_en` cleared by the hardware. The count
  depends on how long the copy takes, not on the model.

- **The interrupt.**

  ```sh
  grep -n "PSS_IRQ\|PSSVM-MSG" rundir/lab04.cases.irq_1/sim.log
  ```

  ```text
  19:PSSVM-MSG: seq: irq waiting
  20:... @ 39600: uvm_test_top.env.m_init.m_seqr@@vseq [PSS_IRQ] inta high: calling notify_irq
  21:PSSVM-MSG: seq: irq INT_SRC_A = 0x2
  22:PSSVM-MSG: seq: irq woken
  33:[PSS_IRQ]     1
  ```

  The exec stops in `get()` after `seq: irq waiting`; no register is read
  while it waits. When the copy ends, the DMA raises `inta`; the bench
  calls `notify_irq`, which finds channel 1's bit in `INT_SRC_A`, clears it
  with the `csr` read, and puts the token that lets the exec go on. The
  summary at the end of the log counts one `[PSS_IRQ]`: the read cleared
  the source, so the pin dropped and the handler ran once.

- **The pin in `waves.fst`** (`--build dbg`): `inta` in `hdl_top` rises at
  the end of the transfer and falls after the handler's `csr` read on the
  host port.

- **One function, two actions.** `poll` and `irq` both call `start_copy`;
  the only difference is `ine_done`. Change the copy in the function, and
  the bus traffic of both cases follows.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/04-sequences -o rundir/start/04-sequences
```

In the copy, the body of `poll_done` is replaced with
`// TODO: read bank[ch].csr until DONE (bit 11, 0x800) is set, counting the reads in polls`.
Write it with `read_val()` and a `while` loop, copy your `dma_seq.pss`
over the lab's (or edit the lab's file directly), and rerun `dfm run tests`
in `labs/04-sequences`. Your answer is right when both cases pass and the
`poll` log ends its `csr` reads with `'h00600818` followed by
`PSSVM-MSG: seq: poll done after 4 CSR reads`.

(Reading `csr` as a `wb_dma_csr_s` struct and testing `csr.done` would
read better, but pssc cannot yet return a struct through `bank[ch]` when
`ch` is known only at run time; with a constant index, as in `notify_irq`,
it can.)

## What's still manual

The functions are called one after another from an `exec` block, in a
single action. Which channel, which addresses and how many words are
numbers the writer picks. [Lab 05](../05-actions/index.md) makes the
transfer an action with fields the solver picks under constraints, so one
action describes every legal copy.
