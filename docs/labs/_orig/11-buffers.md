# Lab 11: Buffers

## Goal

Let the tool work out which actions a test needs. This lab makes a buffer
of memory a flow object: `fill` outputs one, `copy` inputs one and outputs
another, `check` inputs one. Each buffer carries its own claim from lab
10's address space, so its bytes stay reserved from the producer's start
until its consumers end. A test then names only the actions it cares
about; when an input has no producer in the scenario, the tool adds one.
The lab introduces `buffer`, `input` and `output`, a pool of buffers and
`bind`, and inferred actions, including a chain of two.

## What's manual now

In lab 10 a transfer filled its own source and checked its own
destination, in its body. A test that wanted data produced by one action
and moved by another would have to put the two in order and hand the
address over by hand. Up to lab 06 the transfers moved data at fixed
addresses and nothing checked it. In a UVM bench the virtual sequence
starts the "write the pattern" sequence, then the DMA sequence, then the
check, and passes the addresses between them. In PSS each action says
what it consumes and produces; the scenario says what it wants to happen.

## The code

- Lab 08's [dma.pss](../../labs/08-resources/pss/pss_top/actions/dma.pss)
  (channel and `PAUSE` pools, `notify_irq`) and lab 10's
  [mem.pss](../../labs/10-memory/pss/pss_top/actions/mem.pss) (the address
  space `mem` with its two RAMs, `dma_addr`, `start_on`, `route`) are used
  as they are: the `lab8-src` and `lab10-src` file sets in
  [labs/11-buffers/flow.yaml](../../labs/11-buffers/flow.yaml).
- [labs/11-buffers/pss/pss_top/actions/buf.pss](../../labs/11-buffers/pss/pss_top/actions/buf.pss):
  - `buffer mem_b` holds `rand transparent_addr_claim_s<mem_trait_s> mem`,
    `words` and `seed`, with the claim's size (`4 * words`) and alignment
    as constraints.
  - `pool mem_b bufs; bind bufs *;`: every action's buffer inputs and
    outputs exchange objects through this one pool.
  - `fill` has `output mem_b out;` and a constraint that its buffer is in
    if0's RAM (`out.mem.trait.port == 0`). It writes `(seed << 16) | i`
    to each word.
  - `copy` has `input mem_b src; output mem_b dst;`, locks a channel and
    shares `PAUSE` (lab 08). Its constraints carry `words` and `seed`
    across; the DMA moves the words on the ports the two claims' traits
    say.
  - `check` has `input mem_b got;` and reads it back, logging `bad=0` when
    every word matches the seed.
- [labs/11-buffers/pss/pss_top/actions/scenarios.pss](../../labs/11-buffers/pss/pss_top/actions/scenarios.pss):
  - `infer_fill`: `do copy with { dst.mem.trait.port == 1; }; do check;`.
    No `fill`.
  - `infer_chain`: `do check with { got.mem.trait.port == 1; };` and
    nothing else.

## Run it

To run this lab on its own, from its folder:
`cd labs/11-buffers && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/11-buffers/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab11.tests -u log                 # two cases, seed 1 (C engine)
direnv exec . dfm run lab11.tests -f -u log -D seed=2    # another seed (-f: rerun the cases)
direnv exec . dfm run lab11.tests -u log -D engine=py    # on pssc's Python VM
```

The cases write `rundir/lab11.cases.infer_fill_0/sim.log`
and `...infer_chain_1/sim.log`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab11.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/08-resources/pss/pss_top/actions/dma.pss \
    labs/10-memory/pss/pss_top/actions/mem.pss \
    labs/11-buffers/pss/pss_top/actions/buf.pss \
    labs/11-buffers/pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab11.img/pss_top.zbc --export-action pss_top::infer_fill \
    --export-action pss_top::infer_chain
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab11.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/11-buffers/rundir/lab11.img/`.

## What to observe

- **The producer the tool inserted.**
  `grep -o "PSSVM-MSG.*" rundir/lab11.cases.infer_fill_0/sim.log`,
  with seed 1:

  ```
  fill: 0x7d34 (if0) words=12 seed=0x2b0c
  copy: ch0 0x7d34 (if0) -> 0xfea8 (if1) words=12
  check: 0xfea8 (if1) words=12 seed=0x2b0c bad=0
  ```

  The scenario never named `fill`, yet one ran first. Its buffer is the
  copy's source (same address, same seed), and the copy's output is the
  buffer the check read. The addresses flow with the buffers: nothing in
  the scenario passes them along.
- **A chain of two.** In `...infer_chain_1/sim.log`, seed 1:

  ```
  fill: 0x3698 (if0) words=7 seed=0x7151
  copy: ch1 0x3698 (if0) -> 0x83e8 (if1) words=7
  check: 0x83e8 (if1) words=7 seed=0x7151 bad=0
  ```

  The check wants a buffer in if1's RAM, and `fill` writes only if0's, so
  no fill can feed it directly. The tool added a `copy` from if0 to if1
  and a `fill` to feed that.
- **The line count of the test.** `infer_chain`'s activity is two `do`
  lines (one is `route`), and `infer_fill`'s three. Lab 06's `activities`
  scenario named every transfer it ran; lab 10's `xfer` carried the fill
  and the check in its own body. Here the test states the result it wants,
  and the actions it takes to get there come from what each action
  consumes and produces.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/11-buffers -o rundir/start/11-buffers
```

In the starting point, the body of `infer_chain` (in `scenarios.pss`)
after `do route;` is replaced with
`// TODO: check a buffer in if1's RAM; leave the rest to the tool`.
Write it in one line, put your `scenarios.pss` in place of the lab's, and
run `dfm run lab11.tests` again. Your answer is right when both cases
pass and the `infer_chain` log shows a `fill`, a `copy` into if1 and a
`check` with `bad=0`.

## What's still manual

Each run checks one random choice: a seed picks the sizes, the addresses,
the channel and the ports, and nothing records which combinations have
been run. Lab 12 adds coverage: covergroups over the actions' fields, and
`pssc cov` to report which ports, sizes and channels the seeds have hit
and which are still missing.
