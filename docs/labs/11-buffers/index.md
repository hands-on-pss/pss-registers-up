# Lab 11: Buffers

## The point

In [lab 10](../10-memory/index.md) a transfer claimed its own source and
destination, filled the source and checked the destination, all in its
own body. Lab 11 makes a buffer of memory a **flow object**: `fill`
**outputs** one, `copy` **inputs** one and outputs another, `check`
inputs one. The buffer carries its claim on the address space, so its
bytes stay reserved from the producer's start until its consumers end.

What it shows: **a test names only the actions it cares about, and the
tool adds the producers their inputs need, even a chain of two.**

## Before and after

Before, one action did everything, and passing data between actions
would mean putting them in order and handing the address over by hand.
After, each action says what it consumes and produces, and the scenario
says what result it wants.

::::{tab-set}

:::{tab-item} Before: lab 10's xfer fills and checks
```{literalinclude} ../../../labs/10-memory/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 49-58
```
:::

:::{tab-item} After: the buffer and its pool
```{literalinclude} ../../../labs/11-buffers/pss/pss_top/actions/buf.pss
:language: pss
:lines: 26-39
```
:::

:::{tab-item} After: copy's input and output
```{literalinclude} ../../../labs/11-buffers/pss/pss_top/actions/buf.pss
:language: pss
:lines: 56-64
```
:::

:::{tab-item} After: the scenarios
```{literalinclude} ../../../labs/11-buffers/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 10-25
```
:::

::::

In a UVM bench the virtual sequence runs the "write the pattern"
sequence, then the DMA sequence, then the check, and passes the
addresses between them. A sketch (the bench in `platform/uvm/` has no
such code):

```systemverilog
fill_seq  f = fill_seq::type_id::create("f");
copy_seq  c = copy_seq::type_id::create("c");
check_seq k = check_seq::type_id::create("k");
f.start(m_sqr);                                   // the test writer must
c.src = f.addr;  c.words = f.words;               // know the fill is needed,
c.start(m_sqr);                                   // put it first,
k.addr = c.dst;  k.seed = f.seed;                 // and hand each address on
k.start(m_sqr);
```

| | UVM | Lab 11 |
|---|---|---|
| What an action needs | the sequence's fields, set by the caller | `input mem_b src;` |
| What it makes | fields the caller reads afterwards | `output mem_b dst;` |
| Running the producer | the virtual sequence starts it, in order | the tool infers it when no action in the scenario outputs the buffer |
| Passing the address and seed | copied field by field | the buffer object itself flows from output to input |
| Keeping the memory reserved | by convention | the claim lives until the buffer's consumers end |

## The construct, explained

**Buffer objects.** `buffer mem_b { ... }` declares a flow object type
for data in memory. Its fields here are a claim on lab 10's address
space (`rand transparent_addr_claim_s<mem_trait_s> mem`), a word count
and the seed the words were written from. Its constraints set the
claim's size and alignment.

**Inputs and outputs.** `output mem_b out;` in `fill` says the action
produces a buffer; `input mem_b src;` in `copy` says it needs one. A
buffer input must be bound to an output of an action that runs before
it: the producer completes before the consumer starts.

**Pools and bind.** Flow objects travel through a pool:
`pool mem_b bufs; bind bufs *;` in `pss_top` connects every action's
`mem_b` inputs and outputs to that one pool.

**Inferred actions.** When an action in the activity has an input that
no action in the scenario outputs, the tool adds one that can: a `fill`,
or a `copy` (which in turn needs its own input). Constraints on the
input decide which producer fits: `fill` writes only if0's RAM, so a
check of a buffer in if1's RAM needs a `copy` in between.

**Constraints across the flow.** Once an output is bound to an input
they are the same object, so constraints on either side apply to both.
`copy` says `dst.seed == src.seed`, so the check knows what to expect
from the seed the fill chose.

In the PSS standard (LRM), see the chapters on flow objects (buffer
types, inputs and outputs), pools and binding, and action inferencing.

## How the lab goes

1. Read `buf.pss`: the buffer type, the pool, and `fill`, `copy` and
   `check`.
2. Read `scenarios.pss`: two tests that leave out the producers.
3. Run `infer_fill`: the tool adds a `fill` before the `copy`.
4. Run `infer_chain`: the tool adds a `fill` and a `copy` before the
   `check`.
5. Exercise: write `infer_chain`'s one line.

```{mermaid}
flowchart LR
  fill["fill<br/>(inferred)<br/>output: if0 RAM"]:::gen
  copy["copy<br/>input src, output dst<br/>channel from the pool"]:::pss
  check["check<br/>input got<br/>bad=0?"]:::pss
  dut["DMA<br/>if0 RAM to if1 RAM"]:::dut
  fill -- "mem_b" --> copy -- "mem_b" --> check
  copy --> dut
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The diagram shows the chain the tool infers for `infer_chain`: an inferred `fill` feeds `copy` through a `mem_b` buffer, `copy` drives the DMA, and its output buffer feeds `check`.

## What you'll see

`rundir/lab11.cases.infer_chain_1/sim.log`, seed 1:

```text
PSSVM-MSG: fill: 0x3698 (if0) words=7 seed=0x7151
PSSVM-MSG: copy: ch1 0x3698 (if0) -> 0x83e8 (if1) words=7
PSSVM-MSG: check: 0x83e8 (if1) words=7 seed=0x7151 bad=0
```

The test named only the `check`. The tool added a `copy` into if1's RAM
and a `fill` to feed it; the addresses and the seed flowed with the
buffers.

## What's still manual

Each run checks one random choice: the seed picks the sizes, the
addresses, the channel and the ports, and nothing records which
combinations have been run. [Lab 12](../12-coverage/index.md) adds
coverage: covergroups over the actions' fields, and a report of which
ports, sizes and channels the seeds have hit and which are still
missing.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
