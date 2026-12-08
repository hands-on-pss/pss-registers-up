# Lab 01: Hello World

## The point

The bench already has a way to run a scenario: a hand-written UVM sequence,
compiled into the bench and chosen with `+SEQ=`. Lab 01 adds a second way.
The scenario is a PSS **action** with an `exec body`, compiled into an image
that the bench loads when the test starts. The action belongs to the root
**component**, `pss_top`, and the lab adds it with `extend component`.

What it shows: **PSS runs in an existing UVM bench.** Nothing in the bench
changes to run it, and a new scenario does not mean a new bench build.

## Before and after

Before, a scenario is a class in the bench. This is part of the bench's
block-copy scenario, `wb_dma_sw_copy_vseq`: every choice (modes, sizes,
chunks) and every check is written out by hand, and the class is compiled
into the simulator.

After, the scenario is a PSS action outside the bench. Lab 01's action does
the least an action can do, print a message, so that the path from PSS to
the simulator can be seen on its own.

::::{tab-set}

:::{tab-item} Before: a UVM sequence
```{literalinclude} ../../../platform/uvm/tests/wb_dma_sw_copy_vseq.svh
:language: systemverilog
:start-at: "class wb_dma_sw_copy_vseq"
:end-before: "                seq.env      = env;"
```
:::

:::{tab-item} After: a PSS action
```{literalinclude} ../../../labs/01-hello/pss/pss_top/actions/entry_a.pss
:language: pss
:start-at: "import std_pkg"
```
:::

::::

Lab 01 does not replace the copy scenario yet: the labs that follow build up
to it one construct at a time. What changes here is where the scenario
lives, and what it costs to add one:

| | UVM sequence | PSS action |
|---|---|---|
| Where it lives | a class in the bench | a `.pss` file in the lab |
| Built into | the simulator (`simv`) | an image, `pss_top.zbc` |
| Picked at run time by | `+SEQ=<class>` | `+pssvm.run=<action>` |
| A new scenario needs | a bench rebuild | a new image (seconds) |

## The construct, explained

A PSS model is a tree of components, with one at the root. The platform
declares the root, `pss_top`, and leaves it empty:

```{literalinclude} ../../../platform/pss/pss_top.pss
:language: pss
:start-at: "component pss_top"
```

Every lab adds to it from its own files. `extend component pss_top { ... }`
reopens the component and adds what is inside the braces, as if it had been
written in the first declaration. The two files are compiled together, so
the order does not matter.

Inside, the lab declares one **action**, `entry_a`. An action is a unit of
behavior; an `exec body` block is the code that runs when the action runs.
Here it calls `message()`, a function of the standard library `std_pkg`,
which prints at a verbosity level (`LOW` here):

```{literalinclude} ../../../labs/01-hello/pss/pss_top/actions/entry_a.pss
:language: pss
:start-at: "extend component pss_top {"
:emphasize-lines: 3-4
```

Nothing in the PSS says which action the bench may run. The lab's
`flow.yaml` says it: the image **exports** `pss_top::entry_a`, and the test
case names the action to run:

```{literalinclude} ../../../labs/01-hello/flow.yaml
:language: yaml
:start-at: "  - export: img"
:end-before: "  # The starting point"
```

The model declares behavior, and the build decides what is callable. In the
PSS standard (LRM), see the chapters on components, actions and exec
blocks; `extend` is in the chapter on type extension.

## How the lab goes

1. Read `entry_a.pss` and the lab's `flow.yaml`.
2. Run the `hello` case: dfm compiles the image, builds the bench the first
   time, and runs the simulation.
3. Find the action's message in the UVM log.
4. Exercise: start from a copy with the `message()` call removed, write it,
   and rerun.

```{mermaid}
flowchart LR
  plat["platform/pss/pss_top.pss"]:::pss
  lab["entry_a.pss"]:::pss
  build["pssc build<br/>export entry_a"]:::gen
  img["pss_top.zbc"]:::gen
  sim["UVM bench (simv)<br/>+pssvm.run=entry_a"]:::uvm
  log["sim.log<br/>Hello World!"]:::uvm
  plat --> build
  lab --> build
  build --> img --> sim --> log
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
```

Green is PSS you write, yellow is generated, blue is the bench. The bench is
built once; the image is rebuilt whenever the lab's PSS changes.

## What you'll see

The case's log, `rundir/lab01.cases.hello_0/sim.log`, has the generic
sequence picking the action, then the action's message:

```text
UVM_INFO .../platform/uvm/tests/pss_run_vseq.svh(195) @ 0: uvm_test_top.env.m_init.m_seqr@@vseq [PSS_RUN] running entry_a
PSSVM-MSG: Hello World!
```

The first line is the bench: `pss_run_vseq` read `+pssvm.run=entry_a` and
found that action in the image. The second line is your `exec body`. The
message was compiled from PSS after the bench was built, which is the point
of the lab.

## What's still manual

Everything: the action prints, but does not touch the DUT.
[Lab 02](../02-mmio/index.md) reads and writes memory through the
platform's address space.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
