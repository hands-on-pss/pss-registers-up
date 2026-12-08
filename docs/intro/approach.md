# From the registers up

## Gradually decouple

SystemVerilog makes the test writer manage structural relationships by
hand: which register to write in which order, which channel is free, which
buffer a transfer may use, when the device needs setting up. Constraints and
hand-written sequences carry all of it. PSS gives you ways to *model* those
relationships instead, so the tool works them out.

The series removes them one at a time. Lab 1 moves nothing but the place
where the scenario lives. By lab 11 a test names only the result it wants
("check a copied buffer"), and the tool infers the transfers, the buffers
and the setup that lead to it.

```{mermaid}
:caption: Who does what, early and late in the series.

flowchart LR
  subgraph early["Lab 4: the test writer decides"]
    direction TB
    a1[values] --- a2[order] --- a3[channel] --- a4[buffers] --- a5[setup]
  end
  subgraph late["Lab 11: the model decides"]
    direction TB
    b1[intent: 'a checked copy'] --> b2[tool infers transfers,<br/>buffers, channels, setup]
  end
  early --> late
```

The order is bottom-up on purpose. Integration comes first, because it is
what PSS training usually skips and what most often stops a team: how a PSS
model reaches registers, how it gets into a UVM bench, how it waits for an
interrupt. Once those mechanics are plain, the modeling constructs have
something real to drive.

## How each lab is laid out

Every lab has two pages:

- a **description** page: the point of the lab, the code before and after,
  the construct explained with the lab's own code, and what you will see;
- a **hands-on** page: the code tour, the commands, what to look for in the
  output, and an exercise.

Each lab introduces its *hero* construct and explains it there only. Later
labs use it and link back. The [constructs table](../reference/constructs.md)
says which lab owns which construct.

Each lab also shows its benefit rather than asserting it: a log line, a
waveform, a generated file, or the lines a test no longer needs. And each
ends with one line on what is still manual, which the next lab takes on.

## How a lab is built

Every lab uses the same bench, register model and RTL, from the `platform`
package. A lab adds only PSS and a short `flow.yaml` that names its cases.
The model is compiled into an image the bench loads at run time, so
switching lab, or case, never recompiles the SystemVerilog. The
[design section](../design/index.md) shows how the pieces fit.
