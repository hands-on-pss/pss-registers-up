# Lab 09: State

## The point

In [lab 08](../08-resources/index.md) every scenario began with
`do route;`, and a scenario that left it out ran transfers whose
interrupts never reached the bench. Lab 09 makes the engine's setup a
**state object**: whether its interrupts are routed, and at which priority
its transfers run. `setup` **outputs** a set-up engine, `shutdown` outputs
one that is not, and `xfer` **inputs** one and requires it set up. The
scenarios name only transfers (and `shutdown`).

What it shows: **the tool infers the setup a transfer needs, and runs it
first, without the test naming it.**

## Before and after

Before, each scenario starts with the setup it needs, by hand. After,
the transfer says what state it needs, and the tool supplies the action
that makes it so.

::::{tab-set}

:::{tab-item} Before: lab 08 names route
```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 11-14
```

and `route` itself, in lab 08's `xfer.pss`:

```{literalinclude} ../../../labs/08-resources/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 52-57
```
:::

:::{tab-item} After: the state and setup
```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/engine.pss
:language: pss
:lines: 22-41
```
:::

:::{tab-item} After: xfer needs a set-up engine
```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 13-18
```
:::

:::{tab-item} After: the scenario
```{literalinclude} ../../../labs/09-state/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 11-20
```
:::

::::

In a UVM bench the same job is a configuration sequence that each test
must remember to start first, and a flag that later sequences check. A
sketch (the bench in `platform/uvm/` has no such code):

```systemverilog
bit configured;                  // in the env
...
if (!env.configured) begin       // in each test, before its traffic
  cfg_seq.start(vsqr);           // routes interrupts, picks a priority
  env.configured = 1;
end
...
if (!env.configured)             // and in each sequence that needs it
  `uvm_fatal("CFG", "engine not configured")
```

| | UVM | Lab 09 |
|---|---|---|
| What the system is in | a flag or config object, by hand | `state engine_s { rand bool ready; ... }` |
| Its value at the start | whatever the env sets | `constraint initial -> !ready;` |
| A step that needs it set up | checks the flag, or trusts the test | `input engine_s cur; constraint cur.ready;` |
| Who runs the setup | each test, by name | the tool infers `setup` when the state needs it |
| Setup again after a shutdown | the test must remember | inferred again |

## The construct, explained

**State objects.** `state engine_s { ... }` declares a type whose value
persists between actions: one action writes it and later actions read it.
The built-in `initial` field is true only for the value before any action
has written it, so `constraint initial -> !ready;` says the engine starts
not set up.

**State pools.** `pool engine_s eng;` and `bind eng *;` make one state
object that every action in `pss_top` reads and writes. Unlike a resource
pool it holds one value at a time; each `output` replaces it.

**Input and output.** An action with `output engine_s next;` writes a new
value; constraints on `next` say what value. One with
`input engine_s cur;` reads the current value; constraints on `cur` say
what it needs. `shutdown` has both: it reads the state and writes a new
one.

**Action inference.** When an action inputs a state, the tool must find
the action that last wrote it. If none in the activity did, or the last
one wrote a value that breaks the input's constraints, the tool infers an
action whose output satisfies them, and runs it first. Here only `setup`
can. An action the scenario names itself, such as
`do setup with { next.prio == 7; };`, needs nothing in front of it,
because `setup` does not input the state.

In the PSS standard (LRM), see the chapters on flow objects (`state`,
`initial`, `input`, `output`), pools and binding, and the section on
action inference.

## How the lab goes

1. Read `engine.pss`: the state type, its pool, `setup` and `shutdown`.
2. Read `xfer` in `xfer.pss`: the state it inputs and the priority it
   reads.
3. Run the `infer_init` case: four transfers, one inferred `setup`.
4. Run the `reinit` case: two `shutdown`s, and a `setup` after each.
5. Exercise: write the first `shutdown` and the transfer after it.

```{mermaid}
flowchart LR
  state["engine.pss<br/>state engine_s, pool eng<br/>setup: output, shutdown: in/out"]:::pss
  xfer["xfer.pss<br/>xfer: input engine_s<br/>cur.ready"]:::pss
  scen["scenarios.pss<br/>infer_init, reinit<br/>(no setup named)"]:::pss
  img["pssc build<br/>the solver infers setup"]:::gen
  bench["UVM bench"]:::uvm
  dut["DMA<br/>INT_MSK_A, channel prio"]:::dut
  state --> xfer --> scen --> img --> bench --> dut
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The state object and its pool sit in `engine.pss`; `xfer` takes it as input, the scenarios never name `setup`, and the solver infers it before the bench programs the DMA.

## What you'll see

`rundir/lab09.cases.infer_init_0/sim.log`, seed 1:

```text
PSSVM-MSG: setup: interrupts routed, prio=7
PSSVM-MSG: xfer 1: ch1 start words=13 prio=7
PSSVM-MSG: xfer 1: ch1 done
PSSVM-MSG: xfer 2: ch0 start words=13 prio=7
PSSVM-MSG: xfer 2: ch0 done
PSSVM-MSG: xfer 3: ch1 start words=14 prio=7
PSSVM-MSG: xfer 4: ch3 start words=13 prio=7
PSSVM-MSG: xfer 3: ch1 done
PSSVM-MSG: xfer 4: ch3 done
```

One `setup`, before the first transfer, though the scenario names only
transfers. Every transfer runs at the priority `setup` chose.

## What's still manual

The test still says where each transfer reads and writes: each channel
copies a fixed block (`0x100 * ch` to `0x1000 + 0x100 * ch`). Two
transfers that should use different memory, or one that must not overrun
RAM, are the test writer's job. [Lab 10](../10-memory/index.md) lets the
tool allocate those addresses from a memory map.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
