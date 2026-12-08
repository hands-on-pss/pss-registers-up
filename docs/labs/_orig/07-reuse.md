# Lab 07: Reuse

## Goal

Build new tests out of actions that already exist, without copying them,
and change which action a test runs without editing the test. This lab uses
lab 05's `xfer` and `dma` files as they are. It derives two new transfers
from `xfer`, builds two compound actions out of it, and uses an `override`
block to swap the transfers inside one of them. The lab introduces action
inheritance (`:`, `super`), compound actions with action handles, and type
and instance overrides.

## What's manual now

Lab 06 needed a priority on each transfer, so it copied lab 05's `xfer`
into its own `xfer.pss` and changed it
([labs/06-activities/pss/pss_top/actions/xfer.pss](../../labs/06-activities/pss/pss_top/actions/xfer.pss)).
There are now two `xfer` actions to keep in step. In a UVM bench you avoid
this with a derived sequence and a factory override
(`set_type_override_by_type`, `set_inst_override_by_type`). PSS has the same
two tools: a derived action, and an `override` block in the action that
uses it.

## The code

- Lab 05's [dma.pss](../../labs/05-actions/pss/pss_top/actions/dma.pss)
  and [xfer.pss](../../labs/05-actions/pss/pss_top/actions/xfer.pss) are
  not copied: the `lab5-src` task in
  [labs/07-reuse/flow.yaml](../../labs/07-reuse/flow.yaml) builds them into
  this lab's image beside its own files.
- [labs/07-reuse/pss/pss_top/actions/reuse.pss](../../labs/07-reuse/pss/pss_top/actions/reuse.pss):
  - `short_xfer : xfer` inherits every field, constraint and the body of
    `xfer`. It adds `constraint words in [1..4]`, and its body prints a line
    and then runs the inherited body with `super;`.
  - `ch3_xfer : xfer` does the same, with `constraint ch == 3`.
  - `copy_pair` is a compound action: two `xfer` handles, `first` and
    `second`, which its activity runs in turn.
  - `copy_three : copy_pair` runs its base's activity with `super;`, then
    one more `xfer` on ch1.
- [labs/07-reuse/pss/pss_top/actions/scenarios.pss](../../labs/07-reuse/pss/pss_top/actions/scenarios.pss):
  - `compound` runs `copy_pair`, `copy_three` and one `short_xfer`.
  - `overrides` runs one `copy_pair` named `p`, with
    `override { type xfer with short_xfer; instance p.second with ch3_xfer; }`:
    every `xfer` under it becomes a `short_xfer`, except `p.second`, which
    becomes a `ch3_xfer`. The instance override wins over the type
    override. Neither `copy_pair` nor `xfer` is changed.

## Run it

To run this lab on its own, from its folder:
`cd labs/07-reuse && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/07-reuse/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab07.tests -u log                 # both cases, seed 1 (C engine)
direnv exec . dfm run lab07.tests -u log -D seed=2       # another seed
direnv exec . dfm run lab07.tests -u log -D engine=py    # on pssc's Python VM
```

The cases write `rundir/lab07.cases.compound_0/sim.log`
and `rundir/lab07.cases.override_1/sim.log`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab07.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/05-actions/pss/pss_top/actions/dma.pss \
    labs/05-actions/pss/pss_top/actions/xfer.pss \
    labs/07-reuse/pss/pss_top/actions/scenarios.pss \
    labs/07-reuse/pss/pss_top/actions/reuse.pss --root pss_top --api \
    --image rundir/lab07.img/pss_top.zbc --export-action pss_top::compound \
    --export-action pss_top::overrides
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab07.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/07-reuse/rundir/lab07.img/`.

## What to observe

- **The compound actions.**
  `grep -o "PSSVM-MSG.*" rundir/lab07.cases.compound_0/sim.log`
  shows six transfers, each a `xfer:` line followed by `DONE`. With seed 1:

  ```
  xfer: ch1 words=4 ...      # copy_pair: first
  xfer: ch2 words=3 ...      # copy_pair: second
  xfer: ch3 words=4 ...      # copy_three: first   (copy_pair's activity, by super)
  xfer: ch3 words=14 ...     # copy_three: second
  xfer: ch1 words=1 ...      # copy_three: its own xfer, ch1
  short_xfer: ch3            # short_xfer: its own line, then xfer's body
  xfer: ch3 words=1 ...
  ```

  Every transfer has a `DONE` line: the inherited body reads the channel's
  status the same way lab 05's did. `short_xfer` always has 1 to 4 words.
  Lab 05's constraints still hold in it: `src` and `dst` are 16-byte
  aligned, and `dst` is in 0x1000..0x1ff0.
- **The overrides.**
  `grep -o "PSSVM-MSG.*" rundir/lab07.cases.override_1/sim.log`:

  ```
  short_xfer: ch2            # p.first: the type override
  xfer: ch2 words=1 ...
  ch3_xfer: ch3              # p.second: the instance override
  xfer: ch3 words=4 ...
  ```

  `p.second` is a `ch3_xfer`, not a `short_xfer`: an instance override
  wins over a type override. With seed 2 the channels and sizes change
  (`ch1 words=4`, then `ch3 words=3`), but the two subtypes do not. Both
  engines give the same lines.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/07-reuse -o rundir/start/07-reuse
```

In the starting point, the `override` block in `overrides` (in
`scenarios.pss`) is replaced with
`// TODO: every xfer in p a short_xfer, except p.second a ch3_xfer`.
Write it, put your `scenarios.pss` in place of the lab's, and run
`dfm run lab07.tests` again. Your answer is right when both cases pass and
the `override` log shows a `short_xfer:` line, then a `ch3_xfer: ch3`
line. Then try it without the `instance` line: both transfers become
`short_xfer`. Without the `type` line, `p.first` is a plain `xfer`, so its
log has no line of its own before the `xfer:` line.

## What's still manual

The transfers still pick their channel at random or by a constraint, so
the test writer must keep transfers that run at once off the same channel.
Lab 08 makes the channels a resource pool that the tool hands out.
