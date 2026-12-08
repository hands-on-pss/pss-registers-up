# Lab 12: Coverage

## Goal

Measure what the random runs have done. This lab adds a covergroup to lab
10's `xfer`, over the fields the solver picks: how many words it moves,
the channel it locks, the port it reads and the port it writes, and the
cross of the two ports. A bench run records a trace; `pssc cov` bins the
trace, merges it with the seeds run before, reports a score per
covergroup and lists the bins no run has reached. The lab introduces
`covergroup`, `coverpoint`, `bins`, `cross`, `extend action`, and the
`pssc cov` commands `from-trace`, `merge`, `report` and `gaps`.

## What's manual now

Labs 05 to 11 each ran a seed or two and checked the result. Which
transfer sizes, channels and port pairs those seeds happened to pick, no
one recorded: to know whether if0-to-if0 was ever run you would read the
logs. In a UVM bench you write a covergroup in a subscriber or in the
sequence item's class, sample it from a monitor, and read the simulator's
coverage database with its own tool. Here the covergroup sits on the
action whose fields it covers and is sampled each time that action runs,
on either engine, and the same `pssc cov` reads the result.

## The code

- Lab 08's [dma.pss](../../labs/08-resources/pss/pss_top/actions/dma.pss)
  and lab 10's [mem.pss](../../labs/10-memory/pss/pss_top/actions/mem.pss)
  and [xfer.pss](../../labs/10-memory/pss/pss_top/actions/xfer.pss) are used
  as they are: the `lab8-src` and `lab10-src` file sets in
  [labs/12-coverage/flow.yaml](../../labs/12-coverage/flow.yaml).
- [labs/12-coverage/pss/pss_top/actions/cov.pss](../../labs/12-coverage/pss/pss_top/actions/cov.pss):
  `extend action xfer` adds an inline covergroup `xfer_cg` without
  touching lab 10's file:
  - `cp_words`: three bins over `words` (4-7, 8-11, 12-16).
  - `cp_ch`: one bin per channel (`ch.instance_id`, 0-3).
  - `cp_src`, `cp_dst`: the ports, one automatic bin per value.
  - `x_ports`: `cross cp_src, cp_dst`, the four RAM-to-RAM pairs.
- [labs/12-coverage/pss/pss_top/actions/scenarios.pss](../../labs/12-coverage/pss/pss_top/actions/scenarios.pss):
  `cov` runs `route`, then four `xfer`s one after another with everything
  but the tag left to the solver.
- [labs/12-coverage/flow.yaml](../../labs/12-coverage/flow.yaml): the case
  `cov` passes `trace: traces` to `lab.Case` (the bench's
  `+pssvm.trace=traces`), and the task `cov` (`lab.Cov`) bins that trace.

## Run it

To run this lab on its own, from its folder:
`cd labs/12-coverage && direnv exec ../.. dfm run cov -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/12-coverage/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab12.cov -u log                   # the case, then its coverage (seed 1)
direnv exec . dfm run lab12.cov -f -u log -D seed=2      # add seed 2 (-f: rerun the case)
direnv exec . dfm run lab12.cov -f -u log -D engine=py   # the same on pssc's Python VM
```

`lab12.cov` needs `lab12.cases`, so one command runs both. The case writes
`rundir/lab12.cases.cov_0/sim.log` and its trace under
`traces/`. The coverage goes to `rundir/lab12.cov/`:
`seed<N>.json` per seed, `all.json` merged, `report.txt` and `gaps.txt`.

The task runs these `pssc` commands, which you can also run by hand
(`pssc_cov.log` has the exact lines):

```sh
pssc cov from-trace <case>/traces/pss_top.cov.1.pstrace --image <img>/pss_top.zbc -o seed1.json
pssc cov merge seed1.json seed2.json -o all.json
pssc cov report all.json
pssc cov gaps all.cdb --kind cgbin
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab12.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/08-resources/pss/pss_top/actions/dma.pss \
    labs/10-memory/pss/pss_top/actions/mem.pss \
    labs/10-memory/pss/pss_top/actions/xfer.pss \
    labs/12-coverage/pss/pss_top/actions/cov.pss \
    labs/12-coverage/pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab12.img/pss_top.zbc --export-action pss_top::cov
```

`dfm run lab12.cov` then turns the case's trace into coverage (in
`rundir/lab12.cov/`):

```sh
pssc cov from-trace rundir/lab12.cases.cov_0/traces/pss_top.cov.1.pstrace \
    --image rundir/lab12.img/pss_top.zbc -o rundir/lab12.cov/seed1.json
pssc cov merge rundir/lab12.cov/seed1.json -o rundir/lab12.cov/all.json
pssc cov from-trace rundir/lab12.cases.cov_0/traces/pss_top.cov.1.pstrace \
    --image rundir/lab12.img/pss_top.zbc -o rundir/lab12.cov/seed1.cdb
pssc cov merge rundir/lab12.cov/seed1.cdb -o rundir/lab12.cov/all.cdb
pssc cov report rundir/lab12.cov/all.json > rundir/lab12.cov/report.txt
pssc cov gaps rundir/lab12.cov/all.cdb --kind cgbin > \
    rundir/lab12.cov/gaps.txt || true
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab12.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/12-coverage/rundir/lab12.img/`.

## What to observe

- **The report.** After seed 1, the covergroup section of `report.txt`:

  ```
  covergroup       score   goal
  xfer::xfer_cg    90.0%   100%  below goal
  ```

  The rest of the report is the code and register coverage of the same
  run: which statements of the PSS ran and which register fields were
  written and read.
- **The gaps.** `gaps.txt` after seed 1:

  ```
  covergroup xfer::xfer_cg.cp_ch: bins not covered: ch[3]
  covergroup xfer::xfer_cg.x_ports: bins not covered: <auto[0],auto[0]>
  ```

  Seed 1's four transfers locked channels 1, 2, 2 and 0, never 3; they
  read and wrote if0, if1 and both, but never copied from if0's RAM back
  into if0's.
- **The cross filling in.** Run seed 2 and look again: the task merges
  `seed1.json` and `seed2.json`, seed 2 locks channel 3 and copies
  if0 to if0, the score reaches 100% and `gaps.txt` says
  `0 cgbins not covered`. Each seed's file stays, so a third seed adds
  to the two; rerunning a seed replaces its own file.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/12-coverage -o rundir/start/12-coverage
```

In the starting point, the cross in `cov.pss` is replaced with
`// TODO: the cross of the two ports (every RAM-to-RAM pair)`. Write it,
put your `cov.pss` in place of the lab's, and run `dfm run lab12.cov`.
Your answer is right when the case passes and `gaps.txt` names the
port pairs your seeds missed (`<auto[0],auto[0]>` at seed 1).

## What's still manual

Every run so far has been a UVM simulation, with the model driving the
DMA's registers from the bench. The same scenario could run as C on the
target's own processor, or on the host against a model of the DMA. Lab 13
takes one scenario to three places: the UVM bench, a C program built and
run on the host, and a freestanding C build for an embedded core.
