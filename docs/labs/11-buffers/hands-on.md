# Lab 11: Buffers: hands-on

## Goal

Let the tool work out which actions a test needs. This lab makes a buffer
of memory a flow object: `fill` outputs one, `copy` inputs one and
outputs another, `check` inputs one. Each buffer carries its own claim
from lab 10's address space, so its bytes stay reserved from the
producer's start until its consumers end. A test then names only the
actions it cares about; when an input has no producer in the scenario,
the tool adds one. Why, and what the constructs are:
[the lab's description](index.md).

## What's manual now

In lab 10 a transfer filled its own source and checked its own
destination, in its body. A test that wanted data produced by one action
and moved by another would have to put the two in order and hand the
address over by hand. In a UVM bench the virtual sequence starts the
"write the pattern" sequence, then the DMA sequence, then the check, and
passes the addresses between them. In PSS each action says what it
consumes and produces; the scenario says what it wants to happen
([before and after](index.md#before-and-after)).

## The code

**Reused from labs 08 and 10.** Lab 08's `dma.pss` (the channel and
`PAUSE` pools, `notify_irq`) and lab 10's `mem.pss` (the address space
`mem` with its two RAMs, `dma_addr`, `start_on`, `route`) are used as
they are: the `lab8-src` and `lab10-src` file sets in
`labs/11-buffers/flow.yaml`.

**The buffer.** `labs/11-buffers/pss/pss_top/actions/buf.pss`:
`buffer mem_b` holds a claim on `mem`, `words` and `seed`, with the
claim's size (`4 * words`) and alignment as constraints.
`pool mem_b bufs; bind bufs *;` makes every action's buffer inputs and
outputs exchange objects through this one pool.

```{literalinclude} ../../../labs/11-buffers/pss/pss_top/actions/buf.pss
:language: pss
:lines: 26-39
```

**The actions.** In the same file:

- `fill` has `output mem_b out;` and a constraint that its buffer is in
  if0's RAM (`out.mem.trait.port == 0`). It writes `(seed << 16) | i` to
  each word.
- `copy` has `input mem_b src; output mem_b dst;`, locks a channel and
  shares `PAUSE` (lab 08). Its constraints carry `words` and `seed`
  across; the DMA moves the words on the ports the two claims' traits
  say.
- `check` has `input mem_b got;` and reads it back, logging `bad=0` when
  every word matches the seed.

```{literalinclude} ../../../labs/11-buffers/pss/pss_top/actions/buf.pss
:language: pss
:lines: 41-96
```

**The tests.** `scenarios.pss`:

- `infer_fill`: `do copy with { dst.mem.trait.port == 1; }; do check;`.
  No `fill`.
- `infer_chain`: `do check with { got.mem.trait.port == 1; };` and
  nothing else (the exercise).

Both start with `do route;`, as in lab 10.

```{literalinclude} ../../../labs/11-buffers/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 10-25
```

**The lab's build.** `labs/11-buffers/flow.yaml`: two cases,
`infer_fill` and `infer_chain`, both at `UVM_MEDIUM`.

## Run it

From the lab's folder:

```sh
cd labs/11-buffers
dfm run tests                   # both cases, seed 1
dfm run tests -D seed=2         # the same with another seed
```

The cases write `rundir/lab11.cases.infer_fill_0/sim.log` and
`rundir/lab11.cases.infer_chain_1/sim.log`. The run ends with the suite
report:

```text
╭───────────────────────────── Tests (2/2 passed) ─────────────────────────────╮
│ all 2 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab11.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss \
    ../08-resources/pss/pss_top/actions/dma.pss \
    ../10-memory/pss/pss_top/actions/mem.pss pss/pss_top/actions/buf.pss \
    pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab11.img/pss_top.zbc --export-action pss_top::infer_fill \
    --export-action pss_top::infer_chain
```

Lab 08's and lab 10's files go in straight from their own folders. The
build needs nothing extra for the inferred actions: `fill`, `copy` and
`check` are all in `buf.pss`, and only the two scenarios are exported.
Which producers a scenario needs follows from the actions' inputs and
outputs, not from anything on the command line.

## What to observe

- **The producer the tool inserted.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab11.cases.infer_fill_0/sim.log
  ```

  With seed 1:

  ```text
  PSSVM-MSG: fill: 0x7d34 (if0) words=12 seed=0x2b0c
  PSSVM-MSG: copy: ch0 0x7d34 (if0) -> 0xfea8 (if1) words=12
  PSSVM-MSG: check: 0xfea8 (if1) words=12 seed=0x2b0c bad=0
  ```

  The scenario never named `fill`, yet one ran first. Its buffer is the
  copy's source (same address, same seed), and the copy's output is the
  buffer the check read. The addresses flow with the buffers: nothing in
  the scenario passes them along. Seed 2 picks another buffer
  (`fill: 0x68ec (if0) words=12 seed=0x6c6e`, copied to 0x86e8).

- **A chain of two.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab11.cases.infer_chain_1/sim.log
  ```

  With seed 1:

  ```text
  PSSVM-MSG: fill: 0x3698 (if0) words=7 seed=0x7151
  PSSVM-MSG: copy: ch1 0x3698 (if0) -> 0x83e8 (if1) words=7
  PSSVM-MSG: check: 0x83e8 (if1) words=7 seed=0x7151 bad=0
  ```

  The check wants a buffer in if1's RAM, and `fill` writes only if0's,
  so no fill can feed it directly. The tool added a `copy` from if0 to
  if1 and a `fill` to feed that. With seed 2 the chain is the same shape,
  15 words on ch0 (0x26d4 to 0xcac0), and the check reads `bad=0`.

- **The length of the test.** `infer_chain`'s activity is two `do` lines
  (one is `route`), and `infer_fill`'s three. Lab 06's `activities`
  scenario named every transfer it ran; lab 10's `xfer` carried the fill
  and the check in its own body. Here the test states the result it
  wants, and the actions that get there come from what each action
  consumes and produces.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/11-buffers -o rundir/start/11-buffers
```

In the copy, the body of `infer_chain` (in `scenarios.pss`) after
`do route;` is replaced with
`// TODO: check a buffer in if1's RAM; leave the rest to the tool`.
Write it in one line, copy your `scenarios.pss` over the lab's (or edit
the lab's file directly), and rerun `dfm run tests` in `labs/11-buffers`.
Your answer is right when both cases pass and the `infer_chain` log shows
a `fill`, a `copy` into if1 and a `check` with `bad=0`.

## What's still manual

Each run checks one random choice: the seed picks the sizes, the
addresses, the channel and the ports, and nothing records which
combinations have been run. [Lab 12](../12-coverage/index.md) adds
coverage: covergroups over the actions' fields, and a report of which
ports, sizes and channels the seeds have hit and which are still
missing.
