# Troubleshooting

The failures the labs run into most, and what to do about each.

## `dfm` or `pssc` is not found

The tools are on your `PATH` only inside the repo, once direnv has loaded
it. Run `direnv allow` in the repo root (once), and check that
`uvx ivpm update` has fetched `packages/`. See
[Setting up](../intro/setup.md).

## The bench build is killed, or runs out of memory

Building the bench runs Verilator and then the C++ compiler on the code it
generates. Each compiler job can take a gigabyte or more, and dfm runs as
many jobs as the machine has cores. On a machine with little memory the
build stops with a message like `Killed signal terminated program cc1plus`.

Limit the jobs and run again; the build picks up where it stopped:

```sh
DFM_CORES=2 dfm run tests
```

Don't build two labs at once on such a machine. After a failed build, a
case's `sim.log` may be left over from an earlier run: trust the table dfm
prints at the end, not the log's date.

## The first run takes minutes

That is the bench being built: Verilator compiles the RTL and the UVM
environment into a simulator, about 850 MB in the lab's `rundir/`. Each lab
has its own `rundir/`, so each lab builds it once. Later runs only recompile
the lab's PSS into an image, which takes seconds. Changing the seed does not
rebuild anything; changing the engine (`-D engine=py`) rebuilds the bench,
about two minutes.

## `libzbrt-solve.so: cannot open shared object file`

pssc builds its C runtime once and keeps it in `~/.cache/pssc/rt-eng/`. If
that copy has been removed or rebuilt since the bench was built, the
simulator can't find it. Run the tasks again with `-f`:

```sh
dfm run tests -f
```

## `pssc cov` fails before it reads the trace

Lab 12's coverage commands need the coverage database package, which is an
optional part of the PSS tools. Install it into the repo's Python:

```sh
uv pip install -p packages/python/bin/python 'zuspec-be-bc[cov]'
```

and run `dfm run cov` again.

## `dfm run tests cov` does not run both

`dfm run` takes one task per command. Run `dfm run tests`, then
`dfm run cov`.

## A change is not picked up

dfm reruns a task when the files it knows about change. If you changed
something it doesn't track (a tool, a file outside the lab), force the run
with `-f`. To start a lab from scratch, delete its `rundir/`
([Repository layout](layout.md)).

## A case fails

Open the case's log, `rundir/labNN.cases.<case>_0/sim.log` in the lab's
folder (dfm prints the path), and search for `UVM_ERROR` and `UVM_FATAL`.
The PSS messages are in the same log, in the order they ran. To see the bus
and the interrupt lines, run the case with `--build dbg` and open
`waves.fst` beside the log.
