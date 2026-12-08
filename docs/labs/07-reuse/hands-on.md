# Lab 07: Reuse: hands-on

## Goal

Build new tests out of actions that already exist, without copying them,
and change which action a test runs without editing the test. This lab
uses lab 05's `xfer` and `dma` files as they are. It derives two new
transfers from `xfer`, builds two compound actions out of it, and uses an
`override` block to swap the transfers inside one of them. Why, and what
the constructs are: [the lab's description](index.md).

## What's manual now

Lab 06 needed a priority on each transfer, so it copied lab 05's `xfer`
into its own `xfer.pss` and changed it. There are now two `xfer` actions
to keep in step. In a UVM bench you avoid this with a derived sequence
and a factory override (`set_type_override`, `set_inst_override`). PSS
has the same two tools: a derived action, and an `override` block in the
action that uses it ([before and after](index.md#before-and-after)).

## The code

**Lab 05's files.** `labs/05-actions/pss/pss_top/actions/dma.pss` and
`xfer.pss` are not copied: the `lab5-src` task in
`labs/07-reuse/flow.yaml` builds them into this lab's image beside its
own files.

**The derived and compound actions.**
`labs/07-reuse/pss/pss_top/actions/reuse.pss`:

- `short_xfer : xfer` inherits every field, constraint and the body of
  `xfer`. It adds `constraint words in [1..4]`, and its body prints a
  line and then runs the inherited body with `super;`.
- `ch3_xfer : xfer` does the same, with `constraint ch == 3`.
- `copy_pair` is a compound action: two `xfer` handles, `first` and
  `second`, which its activity runs in turn.
- `copy_three : copy_pair` runs its base's activity with `super;`, then
  one more `xfer` on ch1.

```{literalinclude} ../../../labs/07-reuse/pss/pss_top/actions/reuse.pss
:language: pss
:start-at: "extend component pss_top {"
```

**The tests.** `scenarios.pss`:

- `compound` runs `route`, `copy_pair`, `copy_three` and one
  `short_xfer`.
- `overrides` runs one `copy_pair` named `p`, with
  `override { type xfer with short_xfer; instance p.second with ch3_xfer; }`
  (the exercise): every `xfer` under it becomes a `short_xfer`, except
  `p.second`, which becomes a `ch3_xfer`. Neither `copy_pair` nor `xfer`
  is changed.

**The lab's build.** `labs/07-reuse/flow.yaml`: two cases, `compound`
and `override` (runs `overrides`), both at `UVM_MEDIUM`.

## Run it

From the lab's folder:

```sh
cd labs/07-reuse
dfm run tests                   # both cases, seed 1
dfm run tests -D seed=2         # the same with another seed
```

The cases write `rundir/lab07.cases.compound_0/sim.log` and
`rundir/lab07.cases.override_1/sim.log`. The run ends with the suite
report:

```text
╭───────────────────────────── Tests (2/2 passed) ─────────────────────────────╮
│ all 2 passed                                                                 │
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab07.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss ../05-actions/pss/pss_top/actions/dma.pss \
    ../05-actions/pss/pss_top/actions/xfer.pss \
    pss/pss_top/actions/scenarios.pss pss/pss_top/actions/reuse.pss \
    --root pss_top --api --image rundir/lab07.img/pss_top.zbc \
    --export-action pss_top::compound --export-action pss_top::overrides
```

Lab 05's two files are on the command line as they are, read from
`../05-actions`: reuse across labs is only a list of source files. The
derived actions are ordinary actions in the same image; which one runs
for each handle is set by the `override` block in `overrides`, not by the
build.

## What to observe

- **The compound actions.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab07.cases.compound_0/sim.log
  ```

  Six transfers, each a `xfer:` line followed by `DONE`. With seed 1
  (`DONE` lines left out, comments added):

  ```text
  PSSVM-MSG: xfer: ch1 words=4 src=0xef0 dst=0x1160..0x116c bad=0     # copy_pair: first
  PSSVM-MSG: xfer: ch2 words=3 src=0xae0 dst=0x15b0..0x15b8 bad=0     # copy_pair: second
  PSSVM-MSG: xfer: ch3 words=4 src=0x6e0 dst=0x1be0..0x1bec bad=0     # copy_three: first (by super)
  PSSVM-MSG: xfer: ch3 words=14 src=0x480 dst=0x1320..0x1354 bad=0    # copy_three: second
  PSSVM-MSG: xfer: ch1 words=1 src=0x3b0 dst=0x1430..0x1430 bad=0     # copy_three: its own, ch1
  PSSVM-MSG: short_xfer: ch3                                          # short_xfer's line,
  PSSVM-MSG: xfer: ch3 words=1 src=0x710 dst=0x1950..0x1950 bad=0     #   then xfer's body
  ```

  Every transfer has a `DONE` line: the inherited body reads the
  channel's status the same way lab 05's did. `short_xfer` always has 1
  to 4 words. Lab 05's constraints still hold in it: `src` and `dst` are
  16-byte aligned, and `dst` is in `0x1000..0x1ff0`.

- **The overrides.**

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab07.cases.override_1/sim.log
  ```

  ```text
  PSSVM-MSG: short_xfer: ch2
  PSSVM-MSG: xfer: ch2 words=1 src=0x130 dst=0x14b0..0x14b0 bad=0
  PSSVM-MSG: xfer: ch2 DONE csr=0x660818
  PSSVM-MSG: ch3_xfer: ch3
  PSSVM-MSG: xfer: ch3 words=4 src=0x6b0 dst=0x13b0..0x13bc bad=0
  PSSVM-MSG: xfer: ch3 DONE csr=0x660818
  ```

  `p.first` is a `short_xfer` (the type override), and `p.second` a
  `ch3_xfer`, not a `short_xfer`: an instance override wins over a type
  override. With another seed the channel of `p.first` and the sizes
  change, but the two subtypes do not.

- **Compared with UVM.** A UVM factory override is set by the test, in
  its `build_phase`, for everything created after it. The PSS `override`
  block sits in the action that holds the handles, and applies only to
  what is traversed under it; another test can run `copy_pair` with no
  override in the same image.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/07-reuse -o rundir/start/07-reuse
```

In the copy, the `override` block in `overrides` (in `scenarios.pss`) is
replaced with
`// TODO: every xfer in p a short_xfer, except p.second a ch3_xfer`.
Write it, copy your `scenarios.pss` over the lab's (or edit the lab's
file directly), and rerun `dfm run tests` in `labs/07-reuse`. Your answer
is right when both cases pass and the `override` log shows a
`short_xfer:` line, then a `ch3_xfer: ch3` line.

Then try it without the `instance` line: both transfers become
`short_xfer`. Without the `type` line, `p.first` is a plain `xfer`, so
its log has no line of its own before the `xfer:` line.

## What's still manual

The transfers still pick their channel at random or by a constraint, so
the test writer must keep transfers that run at once off the same
channel. [Lab 08](../08-resources/index.md) makes the channels a resource
pool that the tool hands out.
