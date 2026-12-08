# Introduction

## What the series does

Most introductions to the Portable Test and Stimulus Standard (PSS) start
at the top: actions, flow objects, inference. This one starts at the
bottom, with a device you program through registers and a UVM bench that
already tests it. Over fourteen labs it adds PSS to that bench one
construct at a time.

The device is the OpenCores WISHBONE DMA engine (`wb_dma`): software writes
a channel's source, destination and size registers, sets its enable bit, and
waits for the done or error interrupt. The bench is a conventional UVM
environment with a register model and hand-written sequences. Nothing about
it is special to PSS; that is the point. Each lab's PSS model is compiled
into an image that the bench loads at run time, so a new scenario never
means a new SystemVerilog class or a rebuild of the bench.

## Who it is for

Verification engineers who know SystemVerilog and UVM, and are new to PSS.
You do not need to know PSS. You should be comfortable reading a UVM
sequence, a register model and a constraint block.

## What you learn

Each lab takes one job the test writer used to do by hand and hands it to
the model. The labs fall into four groups.

**Integration (labs 1–4): getting PSS into the bench.**
- Run a PSS action in an existing UVM bench, without rebuilding it
  ([lab 1](../labs/01-hello/index.md)).
- Reach memory and registers through an address space that is not tied to
  the bus ([lab 2](../labs/02-mmio/index.md)).
- Use a register model generated from the SystemRDL, by name
  ([lab 3](../labs/03-registers/index.md)).
- Write a programming sequence once, as a function, and run it on polling
  or on interrupts ([lab 4](../labs/04-sequences/index.md)).

**Modeling (labs 5–9): saying what a test means.**
- Actions with random, constrained fields, error cases included
  ([lab 5](../labs/05-actions/index.md)).
- Activities: sequence, parallel, select and schedule instead of fork/join
  ([lab 6](../labs/06-activities/index.md)).
- Compound actions, inheritance and overrides: scenarios built from parts
  ([lab 7](../labs/07-reuse/index.md)).
- Resources: the tool keeps transfers off each other's channels
  ([lab 8](../labs/08-resources/index.md)).
- State objects: the first inference, where the tool adds the setup action
  ([lab 9](../labs/09-state/index.md)).

**Inference and data (labs 10–11): letting the tool fill the gaps.**
- Memory claims: buffers placed in the right RAM, descriptors laid out
  ([lab 10](../labs/10-memory/index.md)).
- Buffers as flow objects: the test names the check it wants, and the tool
  adds the fill and the copy ([lab 11](../labs/11-buffers/index.md)).

**Coverage, portability and scale (labs 12–14).**
- Covergroups tied to the scenario, merged over seeds
  ([lab 12](../labs/12-coverage/index.md)).
- The same scenario in UVM, as host C and as embedded C
  ([lab 13](../labs/13-portability/index.md)).
- Two DMA engines on one system bench, with the unit content reused
  ([lab 14](../labs/14-system/index.md)).

## The path

Each lab ends by naming what is still manual; the next lab takes that on.

```{mermaid}
:caption: The fourteen labs. Each box names what stops being manual.

flowchart LR
  subgraph I["Integration"]
    direction LR
    L1["1 Hello<br/>PSS runs in the bench"] --> L2["2 MMIO<br/>bus-specific access"]
    L2 --> L3["3 Registers<br/>hand-written register layer"]
    L3 --> L4["4 Sequences<br/>copy-pasted sequences"]
  end
  subgraph M["Modeling"]
    direction LR
    L5["5 Actions<br/>choosing values"] --> L6["6 Activities<br/>ordering, fork/join"]
    L6 --> L7["7 Reuse<br/>rewriting scenarios"]
    L7 --> L8["8 Resources<br/>channel conflicts"]
    L8 --> L9["9 State<br/>device setup"]
  end
  subgraph D["Inference and data"]
    direction LR
    L10["10 Memory<br/>buffer placement"] --> L11["11 Buffers<br/>producers and consumers"]
  end
  subgraph S["Coverage, portability, scale"]
    direction LR
    L12["12 Coverage<br/>coverage bookkeeping"] --> L13["13 Portability<br/>per-platform tests"]
    L13 --> L14["14 System<br/>unit-to-system rework"]
  end
  I --> M --> D --> S
```

## What you end up with

A PSS model of the DMA that programs it through its registers, picks legal
transfers, schedules them across the channels, sets up the device and its
buffers on its own, measures its coverage, and runs unchanged in the UVM
bench, as C on a host, and on a two-engine system. You will also have seen
every command the tools run, so you can carry the flow into your own bench.

## How long it takes

Each lab is under an hour of doing; its description page is about five
minutes of reading. The first run builds the bench, which takes a few
minutes. Read [the approach](approach.md), then do [Setup](setup.md);
read [the design](../design/index.md) next, or go straight to
[lab 1](../labs/01-hello/index.md).
