# Flows: how `dfm run tests` works

Every build and run in the series goes through
[DV Flow Manager](https://dv-flow.github.io) (`dfm`). It reads
`flow.yaml` files, works out which tasks a target needs, and runs only
those whose inputs changed. You never call `pssc`, PeakRDL or the
simulator yourself, although each task keeps the commands it ran (see
[Where outputs land](#where-outputs-land)).

## The packages

There are three kinds of `flow.yaml`:

| File | Package | Holds |
|---|---|---|
| {src}`platform/flow.yaml` | `platform` | The DUT, its registers, the UVM bench, the two-engine system bench, the platform's PSS, the knobs (`engine`, `seed`, plus `sim` and `build`) and the task types a lab uses |
| `labs/NN-name/flow.yaml` | `labNN` | One lab: its PSS files, its image and its cases |
| {src}`flow.yaml` (repo root) | `pss-registers-up` | Imports the platform and every lab; its `tests` runs them all |

A lab says `uses: platform` and imports {src}`platform/flow.yaml` by path.
That gives it:

- the knobs, so `-D engine=py` or `-D seed=3` works from the lab's directory;
- the task types `platform.Image` (a lab's image), `platform.Case` (one
  bench run of one exported action), and a few more used by later labs
  (`platform.SysCase`, `platform.CRun`, `platform.Cov`, `platform.Start`);
- a `tests` suite, so `dfm run tests` works in the lab's directory.

The whole of Lab 01's `flow.yaml` (comments dropped):

```{literalinclude} ../../labs/01-hello/flow.yaml
:language: yaml
:start-at: "  tasks:"
:end-before: "  # The starting point"
```

The lab states only what is its own: which PSS files, which actions the
bench may call (`exports:`), and the cases (a name and the action each one
runs). The bench, the register package and the runtime come with the
types.

## What `dfm run tests` runs

Run in `labs/01-hello`, `dfm run tests` builds this graph. Tasks in the
lab's package are green; the rest come from the platform:

```{mermaid}
flowchart LR
  subgraph lab01
    src["pss-src<br/>(pss/**/*.pss)"]:::pss
    img["img<br/>(platform.Image)"]:::pss
    case["cases.hello<br/>(platform.Case)"]:::pss
    tests["tests"]:::pss
  end
  rdl["rdl-src"]:::src
  regs["pss-regs<br/>(peakrdl pss)"]:::gen
  ral["ral<br/>(peakrdl uvm)"]:::gen
  plat["pss-plat-src"]:::src
  rt["pssvm-rt<br/>(engine runtime)"]:::gen
  api["pss-plat-api<br/>(pssc sv-api)"]:::gen
  env["uvm-env"]:::uvm
  sim["sim-img<br/>(Verilator build)"]:::uvm

  rdl --> regs --> img
  rdl --> ral --> env
  plat --> img
  src --> img --> case
  plat --> api --> env
  rt --> api
  rt --> case
  env --> sim --> case --> tests

  classDef src fill:#eeeeee,stroke:#666
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
```

The task definitions behind it:

- `pss-regs`, `ral`: {src}`platform/rdl/flow.yaml`
- `pss-plat-src`: {src}`platform/pss/flow.yaml`
- `pssvm-rt`, `pss-plat-api`, `uvm-env`, `sim-img`, and the types behind
  `platform.Image` and `platform.Case` (`LabImage`, `LabCase`):
  {src}`platform/uvm/flow.yaml`

A case is a run of the one bench test with the generic vseq; the action
and the image are plusargs:

```{literalinclude} ../../platform/uvm/flow.yaml
:language: yaml
:start-at: "  - export: LabCase"
:end-before: "  # ---- self-test images"
```

After the first run the bench is up to date. Editing a lab's PSS reruns
`pss-src`, `img` and the case, not the bench build. Changing `engine` or
`build` rebuilds the bench.

The commands you will use most:

```sh
cd labs/01-hello
dfm run tests -u log              # build what changed, run every case
dfm run tests -t hello            # one case, by its name
dfm run tests -D seed=7           # another solver seed
dfm run tests -D engine=py        # the Python engine instead of C
dfm run tests -t hello --build dbg -f   # rebuild with waves, rerun
```

From the repo root, `dfm run tests` runs the platform's own cases and
every lab's; `dfm run lab01.tests` runs one lab.

(where-outputs-land)=
## Where outputs land

Each task has a directory under `rundir/`, named after the task. Run from
a lab's directory, that is `labs/NN-name/rundir/`; run from the root, it
is `rundir/` at the root.

| Path | What |
|---|---|
| `rundir/lab01.img/pss_top.zbc` | The lab's image |
| `rundir/lab01.img/pssc_build.log` | `pssc build`'s messages (look here when the PSS doesn't compile) |
| `rundir/lab01.img/commands.sh` | The commands the task ran; rerun with `sh commands.sh` |
| `rundir/lab01.cases.hello_0/sim.log` | The simulation log of case `hello` |
| `rundir/lab01.cases.hello_0/waves.fst` | Waveforms, with `--build dbg` |
| `rundir/out/<time>/results.json` | The suite's pass/fail results |

`commands.sh` is written only when the task actually runs, so add `-f` to
force it if the task was up to date.
