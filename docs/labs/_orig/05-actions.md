# Lab 05: Actions with random fields

## Goal

Make one transfer an action whose fields (channel, size, source,
destination) the solver picks, and write constraints that say which values
are legal. Two tests are built from that one action: one that lets the solver
pick everything, and one that forces a transfer past the end of memory so the
channel ends with an error. The lab introduces `rand` fields, constraints
(ranges, `%`, `dist`, `soft`, implication `->`), `exec post_solve`, and
`do ... with { ... }` to narrow an action from a scenario.

## What's manual now

Lab 04 wrote the copy as a function and called it with constants: channel 1,
`0x100` to `0x200`, four words. A second copy meant a second call with other
numbers that the writer picked. In UVM the same job is a sequence item with
`rand` fields and constraints, randomized in a sequence; the error test is a
separate sequence (`wb_dma_err_seq`) that sets up a fault by hand. Here the
legal values are written once, in the action, and each test only says what is
different about it.

## The code

- [labs/05-actions/pss/pss_top/actions/dma.pss](../../labs/05-actions/pss/pss_top/actions/dma.pss):
  the register block and the functions from lab 04, changed for this lab:
  - `start_copy(ch, src, dst, words)` turns on both interrupts, `ine_done`
    and `ine_err`.
  - `notify_irq()` checks the bit of every channel in `INT_SRC_A`, reads that
    channel's `csr` (which clears the interrupt) and puts the value in the
    channel's mailbox, `chs[ch].done`, a `channel_c<bit[32], 1>`.
- [xfer.pss](../../labs/05-actions/pss/pss_top/actions/xfer.pss): action
  `xfer`.
  - Its `rand` fields are `ch` (in `1..3`), `words`, `src`, `dst` and `bad`.
  - Its constraints:
    - `src` is in `0x0..0x0ff0`, and `src` and `dst` are 16-byte aligned.
    - `dist` makes `words` in `1..4` three times as likely as `5..16`.
    - `soft bad == false` makes a good transfer the default.
    - The exercise: a good transfer writes to `0x1000..0x1ff0`; a bad one
      writes to `0x8000..0xfff0`, past the bench's 32 KiB of memory.
  - `post_solve` computes `last`, the address of the last word, from the
    solved values.
  - `body` prints the fields, calls `start_copy`, waits on the channel's
    mailbox, and reports `DONE` or `ERR` from the `csr` it gets back.
  - Action `route` enables the interrupts of channels 1–3 on `inta`
    (`INT_MSK_A` = `0xe`).
- [scenarios.pss](../../labs/05-actions/pss/pss_top/actions/scenarios.pss):
  - `rand_xfers` does `route`, then `xfer` four times with nothing fixed.
  - `err` does `route`, then `xfer with { ch == 1; bad == false; }` and
    `xfer with { ch == 1; bad == true; }`.
- [labs/05-actions/flow.yaml](../../labs/05-actions/flow.yaml): two cases,
  `rand` (runs `rand_xfers`) and `err`, both at `UVM_MEDIUM`.
- The platform adds `seed`, a parameter of the root package that every lab
  case passes to pssvm as `+pssvm.seed`. Its default is 1.

`rand` is a PSS keyword, so the action is `rand_xfers`; the case is still
called `rand`.

## Run it

To run this lab on its own, from its folder:
`cd labs/05-actions && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/05-actions/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab05.tests -u log                 # both cases, seed 1 (C engine)
direnv exec . dfm run lab05.tests -u log -D seed=2       # the same with another seed
direnv exec . dfm run lab05.tests -u log -D engine=py    # on pssc's Python VM
direnv exec . dfm run lab05.tests -u log -D build=dbg    # debug build, with waves
```

The cases write `rundir/lab05.cases.rand_0/sim.log` and
`rundir/lab05.cases.err_1/sim.log` (and `waves.fst` beside
them with `build=dbg`).

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab05.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/05-actions/pss/pss_top/actions/scenarios.pss \
    labs/05-actions/pss/pss_top/actions/dma.pss \
    labs/05-actions/pss/pss_top/actions/xfer.pss --root pss_top --api \
    --image rundir/lab05.img/pss_top.zbc --export-action pss_top::rand_xfers \
    --export-action pss_top::err
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab05.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/05-actions/rundir/lab05.img/`.

## What to observe

- **Solved values, per seed.**
  `grep "xfer:" rundir/lab05.cases.rand_0/sim.log` with seed
  1:

  ```
  PSSVM-MSG: xfer: ch1 words=13 src=0xc10 dst=0x1990..0x19c0 bad=0
  PSSVM-MSG: xfer: ch1 DONE csr=0x660818
  PSSVM-MSG: xfer: ch3 words=7 src=0x2f0 dst=0x1a20..0x1a38 bad=0
  PSSVM-MSG: xfer: ch3 DONE csr=0x660818
  PSSVM-MSG: xfer: ch3 words=3 src=0x2d0 dst=0x19e0..0x19e8 bad=0
  PSSVM-MSG: xfer: ch3 DONE csr=0x660818
  PSSVM-MSG: xfer: ch1 words=2 src=0x820 dst=0x1ec0..0x1ec4 bad=0
  PSSVM-MSG: xfer: ch1 DONE csr=0x660818
  ```

  and with `-D seed=2`:

  ```
  PSSVM-MSG: xfer: ch2 words=4 src=0x220 dst=0x1040..0x104c bad=0
  PSSVM-MSG: xfer: ch2 words=2 src=0x3c0 dst=0x1020..0x1024 bad=0
  PSSVM-MSG: xfer: ch1 words=3 src=0xa10 dst=0x16d0..0x16d8 bad=0
  PSSVM-MSG: xfer: ch3 words=2 src=0x960 dst=0x1db0..0x1db4 bad=0
  ```

  Every value is in its range and aligned, and `bad` is always 0 because of
  the `soft` default. The end address (`..0x19c0`) is `last` from
  `post_solve`: `0x1990 + (13 - 1) * 4`. The same seed gives the same values
  on both engines, so you can reproduce a failing seed.
- **The error path.** `grep "xfer:" rundir/lab05.cases.err_1/sim.log`:

  ```
  PSSVM-MSG: xfer: ch1 words=4 src=0xdb0 dst=0x1c10..0x1c1c bad=0
  PSSVM-MSG: xfer: ch1 DONE csr=0x660818
  PSSVM-MSG: xfer: ch1 words=4 src=0xd0 dst=0xd2f0..0xd2fc bad=1
  PSSVM-MSG: xfer: ch1 ERR csr=0x161019
  ```

  `bad == true` overrides the `soft` default, and the implication moves `dst`
  past memory. The bench's RAM ends the write with a bus error, and the
  channel stops: its `csr` has `INT_ERR` (bit 20) and `ERR` (bit 12), and no
  `INT_DONE` (bit 21) or `DONE` (bit 11). The same `body` reported both
  results.
- **Compared with UVM.**
  [platform/uvm/tests/wb_dma_err_seq.svh](../../platform/uvm/tests/wb_dma_err_seq.svh)
  gets the same check (the channel ends with `INT_ERR`, not `INT_DONE`)
  another way: it tells the memory model to fail one source address, then
  runs a fixed transfer. The PSS test needs no help from the bench. It asks
  for a transfer the hardware cannot complete, and the solver picks the
  addresses.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/05-actions -o rundir/start/05-actions
```

In the starting point, the two constraints on `dst` in `xfer.pss` are
replaced with
`// TODO: a good transfer lands in 0x1000..0x1ff0; a bad one in 0x8000..0xfff0 (past memory)`.
Write them as two implications on `bad`, put your `xfer.pss` in place of the
lab's, and run `dfm run lab05.tests` again. Your answer is right when both
cases pass, every `dst` in the `rand` log is in `0x1000..0x1ff0`, and the
`err` log ends with `ERR csr=0x161019`. Without the constraints, `dst` can be
any aligned address, including one inside the source range or past memory.

## What's still manual

Each test is a list of steps that run one at a time, in a fixed order, and
the channel is a number every `do` picks again. Lab 06 uses activities
(`parallel`, `schedule`, `select`) to say which transfers may overlap, and
lets the tool choose the order.
