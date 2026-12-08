# PSS from the Registers Up: the labs

Fourteen labs that add PSS to a register-programmed device, the OpenCores
WISHBONE DMA (`wb_dma`), one construct at a time. Each lab runs its PSS in
the same UVM bench, on pssc's C engine or its Python VM, and its page says
what is done by hand before the lab and what the lab makes automatic.

## Prerequisites

- Linux, with `git`, `gcc`/`g++` and `make` (Verilator builds the bench in C++)
- Python 3.12 or later (pssc needs it), with its headers (`python3-dev` on Debian/Ubuntu)
- [`direnv`](https://direnv.net/)
- [`ivpm`](https://github.com/fvutils/ivpm) (`pip install ivpm`, or run it with `uvx ivpm`)

Everything else -- Verilator, pssc, dv-flow, the DUT, the UVM library and VIP
-- is fetched into `packages/` by ivpm.

## Setup

From the repo root:

```sh
uvx ivpm update        # fetch the tools, the DUT and the VIP into packages/
direnv allow           # put them on PATH whenever you are in the repo
dfm run smoke          # build the bench and run a few cases
```

Without `direnv allow` in your shell, prefix each command with
`direnv exec .` (as the lab pages do).

## Running a lab

Each lab is a dv-flow package of its own (`labs/NN-name/flow.yaml`, package
`labNN`) that uses the bench, RTL and register model from the `platform`
package (`platform/flow.yaml`). Run it from its own folder:

```sh
cd labs/01-hello
dfm run tests -u log                        # the lab's cases, on pssc's C engine
dfm run tests -u log -D engine=py           # the same on pssc's Python VM
dfm run tests -u log -D build=dbg           # debug build, with waves.fst per case
```

A lab run from its folder builds its own copy of the bench in its own
`rundir/` (about 2 minutes and 850 MB the first time), and a case writes its
UVM log to `labs/NN-name/rundir/labNN.cases.<case>_0/sim.log`.

Or run it from the repo root, where every lab shares one bench:

```sh
dfm run lab01.tests -u log                  # one lab's cases
dfm run tests -u log                        # the platform self-tests and every lab
dfm run tests --tests hello -u log          # one case by name
```

From the root a case writes `rundir/labNN.cases.<case>_0/sim.log`; the lab
pages give paths from the root. The `-D` options are the same both ways.
`dfm run labs-c` generates, builds (with the host's `gcc`) and runs the labs'
C programs (lab 13).

## Under the hood

dfm runs plain commands, and prints each one as it runs it. The bench's
SystemVerilog API comes from the platform PSS alone, once for every lab, in
`rundir/platform.uvm.pss-plat-api/` (paths from the repo root):

```sh
pssc build platform/pss/pss_top.pss --root pss_top --api \
    --image rundir/platform.uvm.pss-plat-api/pss_top_plat.zbc
pssc sv-api rundir/platform.uvm.pss-plat-api/pss_top_plat.zbc \
    -o rundir/platform.uvm.pss-plat-api/pss_top_rt_pkg.sv
```

Each lab then builds its own image, with the register PSS (made from
`platform/rdl/` by `peakrdl pss`), the platform PSS and the lab's actions; the
bench loads it at run time. Each lab page shows that `pssc build` line under
"Under the hood". Every pssc or gcc task also writes its commands to
`commands.sh` in its rundir, with paths relative to there, to copy into a
script or Makefile; rerun them with
`cd rundir/<task> && direnv exec ../.. sh commands.sh`. Lab 13 has a plain
[Makefile](../../labs/13-portability/Makefile) that needs no dfm at all.
To refresh the pages' sections after a change, run each lab's `labNN.img`
(and `lab12.cov`) with `-f`, then `packages/python/bin/python tools/under-the-hood.py`.

## Starting a lab

`labs/NN-name/` holds the solution. The parts you write are marked in it as
exercises; `tools/mk-start.py` copies the lab with each exercise replaced by a
`// TODO:` line that says what goes there:

```sh
packages/python/bin/python tools/mk-start.py labs/01-hello -o rundir/start/01-hello
```

Write your answer in the copy, then copy your files over the lab's (or edit
the lab's files directly) and rerun `dfm run labNN.tests`. Each lab page
says how to tell that your answer is right. `dfm run labs-start` builds every
lab's starting point, to show that each one compiles before you start.

## The labs

| Lab | What it adds |
|-----|--------------|
| [01-hello](01-hello.md) | Run one PSS action in the UVM bench; `extend component` |
| [02-mmio](02-mmio.md) | Read and write memory and a register by address, through an address space |
| [03-registers](03-registers.md) | Access registers by name, from a model generated from the SystemRDL |
| [04-sequences](04-sequences.md) | Poll and interrupt-driven programming sequences as PSS functions |
| [05-actions](05-actions.md) | Random, constrained transfers; the error path |
| [06-activities](06-activities.md) | Ordering transfers: sequence, parallel, select, schedule |
| [07-reuse](07-reuse.md) | Derived and compound actions; type and instance overrides |
| [08-resources](08-resources.md) | Channels as a resource pool: `lock`, `share`, more transfers than channels |
| [09-state](09-state.md) | State objects: the setup action the tool infers and runs again after a shutdown |
| [10-memory](10-memory.md) | Memory claims: buffers the tool places in the RAM on the right port, and a descriptor list |
| [11-buffers](11-buffers.md) | Buffers as flow objects: a test names a copy or a check, and the tool adds the fill and copy it needs |
| [12-coverage](12-coverage.md) | Covergroups over a transfer's fields; `pssc cov` reports and gaps, merged over seeds |
| [13-portability](13-portability.md) | The same scenario in UVM, as host C and as embedded C; the generated C and the seam `nm -u` shows |
| [14-system](14-system.md) | Two engines at once on the system bench; each interrupt serviced on its own engine; lab 8's actions in a component held twice |

The platform every lab builds on -- the RTL, the register description, the
bench, and the `lab.Image` / `lab.Case` / `lab.Cov` / `lab.Start` task types a lab's
`flow.yaml` uses -- is in `platform/`; see the repo [README](../../README.md).
