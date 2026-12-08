# Repository layout

Where the files live: the bench every lab shares, the labs, the tools, and
what a run writes. Paths are relative to the repo root.

## The repo

```text
platform/          the bench every lab runs on (dfm package `platform`)
  flow.yaml          its tasks and knobs (engine, seed); Image, Case, CRun
  lab_tasks.py       the Python behind those tasks
  rtl/               flow.yaml only: the DMA's Verilog, from packages/wb_dma
  rdl/               wb_dma.rdl, wb_dma_ch_regs.rdl: the DMA's registers
  uvm/               the UVM bench of labs 01-13
    tb/                hdl_top.sv, hvl_top.sv, the RAM and the interrupt lines
    env/               the env, the memory agent, the register model setup
    tests/             the tests and sequences; pss_run_vseq runs a PSS action
  system/            the two-DMA bench of lab 14: tb/, env/, tests/, pss/
  pss/               pss_top.pss: the platform's PSS (memory map, registers)
  c/                 dma_bus.c, embedded_main.c: the C side of lab 13
labs/NN-x/         one lab (dfm package `labNN`, which `uses: platform`)
  flow.yaml          its PSS sources, its image and its cases
  pss/pss_top/actions/   the lab's PSS: what you write
labs/13-portability/Makefile   the c-host run without dfm
tools/
  mk-start.py        a lab's starting point (see Setting up)
  under-the-hood.py  the "Under the hood" sections of the hands-on pages
docs/              this site (Sphinx, Markdown)
flow.yaml          the root package: `tests`, `smoke`, `labs-start`, `labs-c`
ivpm.yaml          what `ivpm update` fetches into packages/
packages/          the tools, the DUT and the VIP, fetched by ivpm; not edited
ci/run.sh          what CI runs
```

Each lab is a dfm package of its own. Its `flow.yaml` names the lab's PSS
files and the actions the image exports, and lists the cases; everything
else (the bench, the register model, the runtime) comes from `platform`.

## What a run writes

A lab's run writes everything under `rundir/` in the lab's folder, one
folder per task, named `<package>.<task>`. For lab NN:

| Path (in `labs/NN-x/`) | What it holds |
|---|---|
| `rundir/labNN.cases.<case>_0/sim.log` | the case's UVM log |
| `rundir/labNN.cases.<case>_0/waves.fst` | its waveform, with `--build dbg` |
| `rundir/labNN.img/pss_top.zbc` | the lab's compiled PSS image |
| `rundir/labNN.img/commands.sh` | the `pssc build` command that made it |
| `rundir/labNN.img/pssc_build.log` | pssc's output |
| `rundir/platform.pss-regs/wb_dma_regs_pkg.pss` | the register model, generated from `platform/rdl/` |
| `rundir/platform.uvm.sim-img/` | the built simulator: the slow part of a lab's first run |
| `rundir/platform.sys.sim-img/` | the same for lab 14's system bench |
| `rundir/lab12.cov/` | lab 12: `report.txt`, `gaps.txt`, the coverage databases, `commands.sh` |
| `rundir/lab13.c-host/`, `rundir/lab13.c-embedded/` | lab 13: `gen/` (the C), `cc.log`, `run.log`; c-embedded also `needs.txt` |
| `build/` | lab 13's `make` run: `gen/`, `obj/`, `run.log` |

Deleting `rundir/` starts the lab from scratch; the next run rebuilds the
bench.
