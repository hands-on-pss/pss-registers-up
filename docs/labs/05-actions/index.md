# Lab 05: Actions and constraints

## The point

[Lab 04](../04-sequences/index.md) wrote the copy as a function and called
it with constants: channel 1, `0x100` to `0x200`, four words. A second copy
meant a second call with numbers the writer picked. Lab 05 makes one
transfer an **action with `rand` fields** (channel, size, source,
destination) and **constraints** that say which values are legal. The
solver picks a new legal set each time the action runs.

Two tests are built from that one action: one lets the solver pick
everything; the other forces a transfer past the end of memory, so the
channel ends with an error.

What it shows: **the legal values are written once, in the action, and
each test only says what is different about it.**

## Before and after

Before, the error test is a sequence with fixed numbers and a fault the
bench sets up by hand. After, it is two lines that narrow the one action.

::::{tab-set}

:::{tab-item} Before: UVM error sequence
```{literalinclude} ../../../platform/uvm/tests/wb_dma_err_seq.svh
:language: systemverilog
:start-at: "    task body();"
:end-before: "endclass"
```
:::

:::{tab-item} After: the action
```{literalinclude} ../../../labs/05-actions/pss/pss_top/actions/xfer.pss
:language: pss
:start-at: "    action xfer {"
:end-before: "        exec body {"
```
:::

:::{tab-item} After: the tests
```{literalinclude} ../../../labs/05-actions/pss/pss_top/actions/scenarios.pss
:language: pss
:start-at: "extend component pss_top {"
```
:::

::::

| | UVM sequences | Lab 05 |
|---|---|---|
| Channel, size, addresses | fixed in each sequence | `rand` fields the solver picks |
| What is legal | known to the writer | constraints in the action |
| A new test | a new sequence | `do xfer with { ... }` |
| The error case | the bench injects a bus error | the test asks for a transfer past memory |
| Reproducing a run | the simulator's seed | `-D seed=N`, the same on both engines |

## The construct, explained

**`rand` fields and constraints.** A field declared `rand` is picked by the
solver each time the action is traversed, from the values its constraints
allow. `xfer` has five: `ch` (declared with its range, `in [1..3]`),
`words`, `src`, `dst` and `bad`. Its constraints use:

- **ranges and arithmetic**: `src in [0x0..0x0ff0]`, `src % 16 == 0`;
- **`dist`**: `words` in `1..4` is three times as likely as `5..16`
  (`:/` spreads a weight over a range);
- **`soft`**: `soft bad == false` holds unless something else says
  otherwise, so a good transfer is the default;
- **implication**: `bad -> dst in [0x8000..0xfff0]` applies the range only
  when `bad` is true. The bench's memory ends at `0x7fff`.

**`exec post_solve`** runs after the solver has picked the fields and
before `body`. It computes `last`, the address of the last word, which is
not `rand`:

```{literalinclude} ../../../labs/05-actions/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 38-40
```

**`do ... with`** in an activity (the list of actions a test runs, and
in what order; [lab 06](../06-activities/index.md) covers it) traverses
an action under extra constraints: `do xfer with { ch == 1; bad == true; }` overrides the `soft`
default, and the implication moves `dst` past memory. The `body` is the
same for every transfer: it calls `start_copy`, waits on the channel's
`channel_c` (lab 04's queue), and reports `DONE` or `ERR` from the `csr` the handler hands back.

**The handler, for every channel.** `notify_irq` (in `dma.pss`) now checks
each channel's bit in `INT_SRC_A` and puts that channel's `csr` in its own
`channel_c`, `chs[n].done`, so the action that started the channel gets it.
`ch_c chs[4];` in `pss_top` is an array of four sub-components, one per
channel, each holding one `channel_c` named `done`:

```{literalinclude} ../../../labs/05-actions/pss/pss_top/actions/dma.pss
:language: pss
:lines: 42-52
```

**The seed.** The platform passes `seed`, a parameter of the root package,
to the engine as `+pssvm.seed` (default 1). The same seed gives the same
values on the C engine and on pssc's Python VM.

`rand` is a PSS keyword, so the action is called `rand_xfers`; the case is
still called `rand`.

In the PSS standard (LRM), see the chapters on randomization
specification constructs (`rand`, constraints, `dist`, `soft`,
implication), on exec blocks (`post_solve`), and on activities (`do ...
with`).

## How the lab goes

1. Read `xfer.pss`: the fields, the constraints, `post_solve`, `body`.
2. Run the `rand` case; check every value against its constraint. Run it
   again with another seed.
3. Run the `err` case: the same `body` reports `DONE`, then `ERR`.
4. Exercise: write the two implications on `bad`.

```{mermaid}
flowchart LR
  test["rand_xfers / err<br/>do xfer with"]:::pss
  xfer["action xfer<br/>rand fields, constraints"]:::pss
  solver["solver<br/>seed"]:::gen
  body["post_solve, body<br/>start_copy, get"]:::pss
  bench["UVM bench"]:::uvm
  dut["DMA<br/>memory 0x0..0x7fff"]:::dut
  test --> xfer --> solver --> body --> bench --> dut
  dut -- "inta" --> bench -- "notify_irq" --> body
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The test says what it fixes; the solver fills in the rest within the
action's constraints; the body runs with the values it picked.

## What you'll see

`rundir/lab05.cases.rand_0/sim.log`, seed 1:

```text
PSSVM-MSG: xfer: ch1 words=13 src=0xc10 dst=0x1990..0x19c0 bad=0
PSSVM-MSG: xfer: ch1 DONE csr=0x660818
PSSVM-MSG: xfer: ch3 words=7 src=0x2f0 dst=0x1a20..0x1a38 bad=0
PSSVM-MSG: xfer: ch3 DONE csr=0x660818
PSSVM-MSG: xfer: ch3 words=3 src=0x2d0 dst=0x19e0..0x19e8 bad=0
PSSVM-MSG: xfer: ch3 DONE csr=0x660818
PSSVM-MSG: xfer: ch1 words=2 src=0x820 dst=0x1ec0..0x1ec4 bad=0
PSSVM-MSG: xfer: ch1 DONE csr=0x660818
```

Every value is in its range and aligned; `bad` is 0 because of the `soft`
default. `rundir/lab05.cases.err_1/sim.log`:

```text
PSSVM-MSG: xfer: ch1 words=4 src=0xdb0 dst=0x1c10..0x1c1c bad=0
PSSVM-MSG: xfer: ch1 DONE csr=0x660818
PSSVM-MSG: xfer: ch1 words=4 src=0xd0 dst=0xd2f0..0xd2fc bad=1
PSSVM-MSG: xfer: ch1 ERR csr=0x161019
```

The second transfer writes past memory; the bench's RAM ends the write
with a bus error and the channel stops with `INT_ERR` (bit 20) and `ERR`
(bit 12) set, and no `DONE`.

## What's still manual

Each test is a list of steps that run one at a time, in a fixed order.
[Lab 06](../06-activities/index.md) uses activities (`parallel`,
`schedule`, `select`) to say which transfers may overlap, and lets the tool
choose the order.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
