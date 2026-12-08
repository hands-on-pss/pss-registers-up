# Lab 12: Coverage: hands-on

## Goal

Measure what the random runs have done. This lab adds a covergroup to lab
10's `xfer`, over the fields the solver picks: how many words it moves,
the channel it locks, the port it reads, the port it writes, and the
cross of the two ports. A bench run records a trace; `pssc cov` bins the
trace, merges it with the seeds run before, reports a score per
covergroup and lists the bins no run has reached. Why, and what the
constructs are: [the lab's description](index.md).

## What's manual now

Labs 05 to 11 each ran a seed or two and checked the result. Which
transfer sizes, channels and port pairs those seeds happened to pick, no
one recorded: to know whether if0-to-if0 was ever run you would read the
logs. In a UVM bench you write a covergroup in a subscriber or in the
sequence item's class, sample it from a monitor, and read the simulator's
coverage database with its own tool. Here the covergroup sits on the
action whose fields it covers and is sampled each time that action runs
([before and after](index.md#before-and-after)).

## The code

**Reused from labs 08 and 10.** Lab 08's `dma.pss` and lab 10's `mem.pss`
and `xfer.pss` are used as they are: the `lab8-src` and `lab10-src` file
sets in `labs/12-coverage/flow.yaml`.

**The covergroup.** `labs/12-coverage/pss/pss_top/actions/cov.pss`:
`extend action xfer` adds an inline covergroup `xfer_cg` without
touching lab 10's file.

- `cp_words`: three bins over `words` (4-7, 8-11, 12-16).
- `cp_ch`: one bin per channel (`ch.instance_id`, 0-3).
- `cp_src`, `cp_dst`: the ports, one automatic bin per value.
- `x_ports`: `cross cp_src, cp_dst`, the four RAM-to-RAM pairs.

```{literalinclude} ../../../labs/12-coverage/pss/pss_top/actions/cov.pss
:language: pss
:lines: 10-26
```

**The test.** `scenarios.pss`: `cov` runs `route`, then four `xfer`s one
after another with everything but the tag left to the solver.

```{literalinclude} ../../../labs/12-coverage/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 7-16
```

**The lab's build.** `labs/12-coverage/flow.yaml`: the case `cov` passes
`trace: traces` to `platform.Case`, so the bench writes a trace of the
run into the case's `traces/` folder. The task `cov` (`platform.Cov`)
bins that trace and merges it with the seeds run before.

## Run it

From the lab's folder:

```sh
cd labs/12-coverage
dfm run tests                   # the case, seed 1
dfm run cov                     # bin its trace: report.txt, gaps.txt
```

The case writes `rundir/lab12.cases.cov_0/sim.log` and its trace; the
`cov` task writes `rundir/lab12.cov/report.txt` and `gaps.txt`. The test
run ends with the suite report:

```text
╭───────────────────────────── Tests (1/1 passed) ─────────────────────────────╮
│ all 1 passed                                                                 │
```

Then a second seed, which the `cov` task adds to the first:

```sh
dfm run tests -D seed=2
dfm run cov -D seed=2
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab12.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss \
    ../08-resources/pss/pss_top/actions/dma.pss \
    ../10-memory/pss/pss_top/actions/mem.pss \
    ../10-memory/pss/pss_top/actions/xfer.pss pss/pss_top/actions/cov.pss \
    pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab12.img/pss_top.zbc --export-action pss_top::cov
```

`dfm run cov` then turns the case's trace into coverage (in
`rundir/lab12.cov/`):

```sh
pssc cov from-trace \
    rundir/lab12.cases.cov_0/traces/pss_top.cov.1.pstrace \
    --image rundir/lab12.img/pss_top.zbc -o rundir/lab12.cov/seed2.json
pssc cov merge rundir/lab12.cov/seed1.json rundir/lab12.cov/seed2.json \
    -o rundir/lab12.cov/all.json
pssc cov from-trace \
    rundir/lab12.cases.cov_0/traces/pss_top.cov.1.pstrace \
    --image rundir/lab12.img/pss_top.zbc -o rundir/lab12.cov/seed2.cdb
pssc cov merge rundir/lab12.cov/seed1.cdb rundir/lab12.cov/seed2.cdb \
    -o rundir/lab12.cov/all.cdb
pssc cov report rundir/lab12.cov/all.json > rundir/lab12.cov/report.txt
pssc cov gaps rundir/lab12.cov/all.cdb --kind cgbin > \
    rundir/lab12.cov/gaps.txt || true
```

This is the seed-2 run: it bins this seed's trace into `seed2.*` and
merges every `seed*` file already in the folder. Each step is done twice,
once into `.json` (read by `report`) and once into a UCIS `.cdb` (read by
`gaps`). `from-trace` reads the trace together with the image the case
ran, the same `pss_top.zbc` the build above wrote.

## What to observe

- **What seed 1 chose.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab12.cases.cov_0/sim.log | grep words
  ```

  ```text
  PSSVM-MSG: xfer 1: ch1 words=10 src=0x9e9c (if1) dst=0x8db4 (if1)
  PSSVM-MSG: xfer 1: ch2 words=5 src=0x8ce8 (if1) dst=0xec74 (if1)
  PSSVM-MSG: xfer 1: ch2 words=13 src=0x60b8 (if0) dst=0xd3b8 (if1)
  PSSVM-MSG: xfer 1: ch0 words=11 src=0xee5c (if1) dst=0x5f0 (if0)
  ```

  Each transfer is followed by a `checked bad=0` line.

- **The report.** The covergroup section of `rundir/lab12.cov/report.txt`
  after seed 1:

  ```text
  covergroup       score   goal
  xfer::xfer_cg    90.0%   100%  below goal
  ```

  The rest of the report is the code and register coverage of the same
  run: which statements of the PSS ran (by scope) and which register
  fields were written and read.

- **The gaps.** `rundir/lab12.cov/gaps.txt` after seed 1:

  ```text
  covergroup xfer::xfer_cg.cp_ch: bins not covered: ch[3]
  covergroup xfer::xfer_cg.x_ports: bins not covered: <auto[0],auto[0]>
  ```

  Seed 1's four transfers locked channels 1, 2, 2 and 0, never 3; they
  read and wrote if0, if1 and both, but never copied from if0's RAM back
  into if0's. The log above says the same, but here no one had to read it.

- **The cross filling in.** After seed 2, `rundir/lab12.cov/` holds
  `seed1.json` and `seed2.json` (and `.cdb`), and the report is their
  merge:

  ```text
  covergroup       score   goal
  xfer::xfer_cg   100.0%   100%
  ```

  `gaps.txt` ends `0 cgbins not covered`. Seed 2's transfers locked
  channels 0, 2, 1 and 3 and copied if0 to if0 twice (on ch2 and ch3),
  which fills both gaps. Each seed's file stays, so a third seed adds to
  the two; rerunning a seed replaces its own file.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/12-coverage -o rundir/start/12-coverage
```

In the copy, the cross in `cov.pss` is replaced with
`// TODO: the cross of the two ports (every RAM-to-RAM pair)`. Write it,
copy your `cov.pss` over the lab's (or edit the lab's file directly), and
rerun `dfm run tests` and `dfm run cov` in `labs/12-coverage`. Your
answer is right when the case passes and `gaps.txt` names the port pairs
your seeds missed (`<auto[0],auto[0]>` at seed 1 alone).

## What's still manual

Every run so far has been a UVM simulation, with the model driving the
DMA's registers from the bench. The same scenario could run as C on the
target's own processor, or on the host against a model of the DMA.
[Lab 13](../13-portability/index.md) takes one scenario to three places:
the UVM bench, a C program built and run on the host, and a freestanding
C build for an embedded core.
