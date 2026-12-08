# Commands

The commands the labs use, in one place. Each lab's hands-on page says which
of them it needs and what they print. They assume the setup in
[Setting up](../intro/setup.md): `dfm` and `pssc` are on your `PATH` in the
repo.

## Running a lab

Run these from the lab's folder (`cd labs/NN-x`).

| Command | What it does | Lab |
|---|---|---|
| `dfm run tests` | builds what is out of date, runs every case of the lab at seed 1, prints a table of the cases | all |
| `dfm run tests -t <case>` | runs one case, by name | all |
| `dfm run tests --build dbg` | the debug build: the case also writes `waves.fst` | all |
| `dfm run tests -D seed=N` | runs the cases with another seed of the PSS solver | all |
| `dfm run tests -D engine=py` | runs the PSS on pssc's Python VM instead of its C engine; rebuilds the bench | [05](../labs/05-actions/hands-on.md) |
| `dfm run cov` | bins the trace of the `cov` case at this seed (`-D seed=N`), merges it with the seeds run before: `report.txt`, `gaps.txt` | [12](../labs/12-coverage/hands-on.md) |
| `dfm run c-host` | generates the scenario as C, builds it and runs it on the host | [13](../labs/13-portability/hands-on.md) |
| `dfm run c-embedded` | generates freestanding C, lists what it needs from the platform, runs it | [13](../labs/13-portability/hands-on.md) |
| `dfm run c` | runs `c-host` and `c-embedded` | [13](../labs/13-portability/hands-on.md) |
| `make -C labs/13-portability [SEED=N]` | the c-host run as a plain Makefile, from the repo root | [13](../labs/13-portability/hands-on.md) |

## Options for any `dfm run`

| Option | What it does |
|---|---|
| `-D seed=N` | the seed of the PSS solver (default 1) |
| `-D engine=py` | pssc's Python VM, embedded in the simulator; the default `c` is pssc's C engine over DPI-C |
| `-t <case>` | one case of a suite |
| `--build dbg` | the debug build of the bench, with waveforms |
| `-f` | runs the tasks again even when dfm thinks they are up to date |
| `-u log` | plain line-by-line output instead of the live display; use it when you send the output to a file |
| `DFM_CORES=2 dfm run ...` | limits how many jobs dfm runs at once; use it when a build runs out of memory ([Troubleshooting](troubleshooting.md)) |

`dfm run` takes one task per command: run `tests` and then `cov`, not both
in one line.

## From the repo root

| Command | What it does |
|---|---|
| `dfm run tests` | every case of every lab, and the platform's own UVM and system cases |
| `dfm run smoke` | the quick subset CI runs: the UVM `sw_copy` case and each lab's first case |
| `dfm run labNN.tests` | one lab's cases, e.g. `dfm run lab05.tests` |
| `dfm run labs-start` | builds every lab's starting point into an image, to check they compile |
| `dfm run labs-c` | every C run (`lab13.c-host`, `lab13.c-embedded`) |

## pssc

dfm runs pssc for you. The hands-on pages show the commands it ran under
"Under the hood"; these are the forms they use.

| Command | What it does | Lab |
|---|---|---|
| `pssc build <files> --root pss_top --api --image <out>.zbc --export-action pss_top::<a>` | compiles the PSS into an image the bench loads at run time; `--export-action` names an action the bench may run | [01](../labs/01-hello/hands-on.md) |
| `pssc run <files> --root pss_top::<a> --seed N` | runs one action once, with no simulator | [02](../labs/02-mmio/hands-on.md) |
| `pssc cov from-trace <trace> --image <img>.zbc -o <out>.json` | bins a run's trace into coverage | [12](../labs/12-coverage/hands-on.md) |
| `pssc cov merge <a> <b> -o <out>` | merges the coverage of several runs | [12](../labs/12-coverage/hands-on.md) |
| `pssc cov report <db>` | a score per covergroup | [12](../labs/12-coverage/hands-on.md) |
| `pssc cov gaps <db> --kind cgbin` | the bins no run has reached | [12](../labs/12-coverage/hands-on.md) |
| `pssc compile -t c-host`, `-t c-embedded` | generates the scenario as C | [13](../labs/13-portability/hands-on.md) |

Each pssc or gcc task writes the commands it ran to `commands.sh` in its run
folder (see [Repository layout](layout.md)). To run them again by hand:
`cd <run folder> && sh commands.sh`.

## Tools in the repo

Run these from the repo root.

| Command | What it does |
|---|---|
| `python tools/mk-start.py labs/NN-x -o rundir/start/NN-x` | copies a lab with each exercise replaced by a `// TODO:` line: your starting point |
| `python tools/under-the-hood.py [--check] [docs/labs/NN-x/hands-on.md]` | writes a hands-on page's "Under the hood" commands from the lab's `commands.sh`; `--check` only reports pages that are out of date |
