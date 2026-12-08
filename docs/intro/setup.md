# Setup

## Prerequisites

- Linux, with `git`, `gcc`/`g++` and `make` (Verilator builds the bench in
  C++).
- Python 3.12 or later, with its headers (`python3-dev` on Debian/Ubuntu).
- [`direnv`](https://direnv.net/).
- [`ivpm`](https://github.com/fvutils/ivpm) (`pip install ivpm`, or run it
  with `uvx ivpm`).

Everything else (Verilator, pssc, dv-flow, the DUT, the UVM library and the
WISHBONE VIP) is fetched into `packages/` by ivpm.

## Get the tools

From the repo root:

```sh
uvx ivpm update      # fetch the tools, the DUT and the VIP into packages/
direnv allow         # once: puts them on PATH whenever you are in the repo
```

After `direnv allow`, `dfm` (the dv-flow runner) and `pssc` (the PSS
compiler) are on your `PATH` in the repo and every folder under it. The
commands in these pages assume that.

## First run

Each lab is run from its own folder. Try lab 1:

```sh
cd labs/01-hello
dfm run tests
```

The first run builds the bench: Verilator compiles the RTL and the UVM
environment into a simulator. That takes a few minutes and about 850 MB in
the lab's `rundir/`. Later runs reuse it; a lab's PSS is compiled into an
image the bench loads at run time, so changing the PSS never rebuilds the
bench.

If the build is killed for lack of memory, see
[Troubleshooting](../reference/troubleshooting.md).

## Running a lab

The same three commands work in every lab:

```sh
dfm run tests                    # every case in the lab
dfm run tests -t <case>          # one case, by name
dfm run tests -t <case> --build dbg   # the debug build: also writes waves.fst
```

A case writes its UVM log to `rundir/labNN.cases.<case>_0/sim.log` in the
lab's folder, and with `--build dbg` a waveform, `waves.fst`, beside it. Open
it with GTKWave or Surfer. dfm prints a table of the cases at the end, with
the path of each log.

The PSS runs on pssc's C engine, linked into the simulator over DPI-C.

## Starting a lab

Each `labs/NN-name/` folder holds the lab's solution. The parts you write
are marked in it as exercises; `tools/mk-start.py` copies a lab with each
exercise replaced by a `// TODO:` line that says what goes there:

```sh
python tools/mk-start.py labs/01-hello -o rundir/start/01-hello
```

Write your answer in the copy, copy your files over the lab's (or edit the
lab's files directly), and run `dfm run tests` again. Each hands-on page
says how to tell that your answer is right.

## Seeing the commands

dfm runs plain commands and prints each one. Every pssc or gcc task also
writes the commands it ran to `commands.sh` in its run folder, with paths
relative to there, so you can copy the flow into a script or Makefile of
your own. Each hands-on page shows its lab's `pssc build` line under
"Under the hood", and [Flows](../design/flows.md) shows how the tasks fit
together.
