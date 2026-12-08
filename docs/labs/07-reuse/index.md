# Lab 07: Reuse

## The point

[Lab 06](../06-activities/index.md) needed a priority on each transfer, so
it copied lab 05's `xfer` into its own file and changed it. There are now
two `xfer` actions to keep in step. Lab 07 builds new tests out of lab
05's `xfer` **without copying it**: it derives new transfers from it
(`short_xfer : xfer`, `super`), builds **compound actions** out of action
handles, and uses an **`override`** block to swap the transfers inside
one of them without editing it.

What it shows: **a test can change what an existing action does, or which
action runs inside another, without touching either.**

## Before and after

Before, a variant of `xfer` is a copy of it. After, it is a few lines that
name what is different, and a test picks the variant with an override.

::::{tab-set}

:::{tab-item} Before: lab 06's copy of xfer
```{literalinclude} ../../../labs/06-activities/pss/pss_top/actions/xfer.pss
:language: pss
:start-at: "    action xfer {"
:end-before: "    // Route the done/error"
```
:::

:::{tab-item} After: derived and compound actions
```{literalinclude} ../../../labs/07-reuse/pss/pss_top/actions/reuse.pss
:language: pss
:start-at: "extend component pss_top {"
```
:::

:::{tab-item} After: the overrides
```{literalinclude} ../../../labs/07-reuse/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 21-33
```
:::

::::

In a UVM bench the same two tools are a derived sequence
(`class wb_dma_err_seq extends wb_dma_base_seq`) and a factory override,
set by the test before the sequence is created:

```systemverilog
xfer_seq::type_id::set_type_override(short_xfer_seq::get_type());
xfer_seq::type_id::set_inst_override(ch3_xfer_seq::get_type(), "p.second", this);
```

The bench in `platform/uvm/` has no overrides; the lines above only show
the UVM idiom the PSS block matches.

| | UVM | Lab 07 |
|---|---|---|
| A variant of a step | `class b extends a`, `super.body()` | `action b : a`, `super;` in `exec body` |
| Steps built from steps | a virtual sequence that starts sub-sequences | a compound action with action handles |
| Swap every `a` for `b` | `set_type_override` | `override { type a with b; }` |
| Swap one instance | `set_inst_override` | `override { instance p.second with b; }` |
| Where the swap lives | the test's `build_phase` | the action that uses the handles |

## The construct, explained

**Inheritance.** `action short_xfer : xfer` gets every field, constraint
and exec block of `xfer`. It adds `constraint words in [1..4]`, which
holds together with the inherited ones. Its own `exec body` replaces the
inherited one; `super;` inside it runs the inherited body.

**Compound actions and handles.** `xfer first;` declares an action handle
in `copy_pair`; the activity traverses it by name (`first;`). A derived
compound action, `copy_three : copy_pair`, has the same handles, and
`super;` in its activity runs the base's activity first.

**Overrides.** An `override` block in an action applies to every action
traversed under it:

- `type xfer with short_xfer;` makes every `xfer` a `short_xfer`;
- `instance p.second with ch3_xfer;` makes only the handle `p.second` a
  `ch3_xfer`. An instance override wins over a type override.

The replacement must be derived from the type it replaces. Neither
`copy_pair` nor `xfer` changes.

**Reuse at the file level.** Lab 05's `dma.pss` and `xfer.pss` are not
copied: the `lab5-src` task in `labs/07-reuse/flow.yaml` builds them into
this lab's image beside its own two files.

In the PSS standard (LRM), see the chapters on actions (inheritance,
`super`), on activities (action handles, compound actions) and on type
inheritance and overrides (`override`).

## How the lab goes

1. Read `reuse.pss`: two derived transfers, two compound actions.
2. Run the `compound` case: six transfers, all from lab 05's body.
3. Read `overrides` in `scenarios.pss`; run the `override` case and see
   which subtype ran for each handle.
4. Exercise: write the `override` block, then drop one line at a time.

```{mermaid}
flowchart LR
  lab5["lab 05<br/>dma.pss, xfer.pss"]:::pss
  reuse["reuse.pss<br/>short_xfer, ch3_xfer<br/>copy_pair, copy_three"]:::pss
  scen["scenarios.pss<br/>compound, overrides"]:::pss
  img["pssc build<br/>one image"]:::gen
  bench["UVM bench"]:::uvm
  dut["DMA"]:::dut
  lab5 --> reuse --> scen --> img --> bench --> dut
  lab5 --> img
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

Lab 05's files go into the image unchanged; this lab only adds actions
derived from them and the tests that use them.

## What you'll see

`rundir/lab07.cases.compound_0/sim.log`, seed 1 (the start lines):

```text
PSSVM-MSG: xfer: ch1 words=4 src=0xef0 dst=0x1160..0x116c bad=0
PSSVM-MSG: xfer: ch2 words=3 src=0xae0 dst=0x15b0..0x15b8 bad=0
PSSVM-MSG: xfer: ch3 words=4 src=0x6e0 dst=0x1be0..0x1bec bad=0
PSSVM-MSG: xfer: ch3 words=14 src=0x480 dst=0x1320..0x1354 bad=0
PSSVM-MSG: xfer: ch1 words=1 src=0x3b0 dst=0x1430..0x1430 bad=0
PSSVM-MSG: short_xfer: ch3
PSSVM-MSG: xfer: ch3 words=1 src=0x710 dst=0x1950..0x1950 bad=0
```

Two from `copy_pair`, three from `copy_three` (two by `super`, then its
own on ch1), and the `short_xfer`, which prints its line and then runs
lab 05's body. `rundir/lab07.cases.override_1/sim.log`:

```text
PSSVM-MSG: short_xfer: ch2
PSSVM-MSG: xfer: ch2 words=1 src=0x130 dst=0x14b0..0x14b0 bad=0
PSSVM-MSG: xfer: ch2 DONE csr=0x660818
PSSVM-MSG: ch3_xfer: ch3
PSSVM-MSG: xfer: ch3 words=4 src=0x6b0 dst=0x13b0..0x13bc bad=0
PSSVM-MSG: xfer: ch3 DONE csr=0x660818
```

`p.first` became a `short_xfer` (the type override); `p.second` a
`ch3_xfer` (the instance override wins).

## What's still manual

The transfers still pick their channel at random or by a constraint, so
the writer must keep transfers that run at once off the same channel.
[Lab 08](../08-resources/index.md) makes the channels a resource pool
that the tool hands out.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
