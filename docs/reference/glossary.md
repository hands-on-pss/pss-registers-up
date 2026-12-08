# Glossary

The terms these pages use. For the PSS constructs, and the lab that
explains each, see [Constructs by lab](constructs.md).

## The bench and the DUT

DUT
: The design under test: the Wishbone DMA controller `wb_dma` from
  freecores, configured with four channels, on a Wishbone bus. See [The DMA](../design/dma.md).

Bench
: The UVM testbench around the DUT, simulated with Verilator: a RAM, the
  interrupt lines, a register model, and the sequences that run PSS. See
  [The testbench](../design/testbench.md).

Platform
: The part every lab shares: the bench, the register model and the
  platform's PSS (`platform/`). A lab adds only its own PSS and its cases.

Register model
: The DMA's registers described once in SystemRDL (`platform/rdl/`), and
  generated from there as a UVM register model and as a PSS package.

SystemRDL
: A standard language for describing registers. PeakRDL is the tool that
  reads it and writes the generated models.

Virtual sequence (vseq)
: A UVM sequence that drives other sequences. The labs' bench runs a PSS
  action from one (`pss_run_vseq`).

## PSS and pssc

PSS
: The Portable Test and Stimulus Standard (Accellera): a language for
  describing what a test does once, and generating it for a simulator, C
  on a host, or firmware on a chip.

pssc
: The PSS compiler the labs use. It compiles the PSS, solves the random
  choices, and runs it or writes it out as C.

Image
: The lab's compiled PSS (`pss_top.zbc`), written by `pssc build`. The
  bench loads it at run time, so changing PSS never rebuilds the bench.

Exported action
: An action the image lets the bench run, named with `--export-action`.
  Each case runs one.

Engine
: What runs the image inside the simulator: pssc's C engine, linked in
  over DPI-C (the default), or its Python VM (`-D engine=py`).

pssvm
: pssc's runtime inside the simulator. The plusargs `+pssvm.img=<image>`
  and `+pssvm.run=<action>` tell it which image to load and which exported
  actions to run. See [How PSS gets into the bench](../design/pss-in-bench.md).

Solver
: The part of pssc that picks values for random fields within the
  constraints, and picks the actions inference adds. The seed decides its
  choices.

Seed
: The number the solver starts from (`-D seed=N`). The same seed gives the
  same run.

Trace
: A record of what a run did, written by the bench; lab 12 bins it into
  coverage with `pssc cov`.

c-host, c-embedded
: pssc's C targets: a C program that runs on the host, and freestanding C
  for firmware on the chip, which needs a few functions from the platform
  (lab 13).

## dfm and the repo

dfm
: The runner of DV Flow: it runs the tasks a `flow.yaml` describes, in
  order, and only those that are out of date.

Package
: A `flow.yaml` and its tasks. The platform is one; each lab is one that
  uses it.

Task
: One step of a flow: generate the register model, compile the PSS, build
  the bench, run a case. `dfm run <task>` runs it and what it needs.

Case
: One run of the bench with one exported action, e.g. `hello` in lab 1.

Suite
: A lab's cases together (`labNN.cases`); `tests` runs them and prints the
  table of results.

rundir
: The folder a lab's runs write into, one subfolder per task. See
  [Repository layout](layout.md).

ivpm
: The tool that fetches the tools, the DUT and the VIP into `packages/`
  (`uvx ivpm update`).

Starting point
: A copy of a lab with each exercise replaced by a `// TODO:` line, made by
  `tools/mk-start.py`.
