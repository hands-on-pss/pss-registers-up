# Lab 12: Coverage

## The point

Labs 05 to 11 each ran a seed or two and checked the result, but nothing
recorded what those seeds chose: which sizes, which channels, which
port pairs. Lab 12 adds a **covergroup** to lab 10's `xfer`, over the
fields the solver picks. A run records a trace; `pssc cov` bins it,
merges it with the seeds run before, scores the covergroup and lists the
bins no run has reached.

What it shows: **the coverage model sits on the action whose fields it
covers, and one command reads it back, whichever seed or engine ran.**

## Before and after

Before, the random fields of `xfer` were picked and used, and the only
record of what was picked was the log. After, a covergroup added from a
new file says which values matter, and the report says which of them the
seeds have hit.

::::{tab-set}

:::{tab-item} Before: lab 10's xfer and its random fields
```{literalinclude} ../../../labs/10-memory/pss/pss_top/actions/xfer.pss
:language: pss
:lines: 19-35
```
:::

:::{tab-item} After: the covergroup, added from outside
```{literalinclude} ../../../labs/12-coverage/pss/pss_top/actions/cov.pss
:language: pss
:lines: 10-26
```
:::

:::{tab-item} After: the scenario to measure
```{literalinclude} ../../../labs/12-coverage/pss/pss_top/actions/scenarios.pss
:language: pss
:lines: 7-16
```
:::

::::

In a UVM bench the covergroup goes in a subscriber (or the sequence
item's class), a monitor feeds it transactions, and the simulator's own
tool reads its coverage database. A sketch (the bench in `platform/uvm/`
has no such code):

```systemverilog
class xfer_cov extends uvm_subscriber #(dma_xfer_item);
  covergroup xfer_cg with function sample(dma_xfer_item t);
    cp_words : coverpoint t.words { bins small = {[4:7]};
                                    bins mid = {[8:11]}; bins large = {[12:16]}; }
    cp_ch    : coverpoint t.ch    { bins ch[] = {[0:3]}; }
    cp_src   : coverpoint t.src_sel;
    cp_dst   : coverpoint t.dst_sel;
    x_ports  : cross cp_src, cp_dst;
  endgroup
  function void write(dma_xfer_item t); xfer_cg.sample(t); endfunction
endclass
```

| | UVM | Lab 12 |
|---|---|---|
| Where the covergroup lives | a subscriber or the item's class | on the action, via `extend action xfer` |
| What samples it | a monitor's analysis port, wired in the env | each run of `xfer` |
| What it reads | fields copied into a transaction | the action's own random fields |
| Merging seeds and reporting | the simulator vendor's tool | `pssc cov merge`, `report`, `gaps` |

## The construct, explained

**Covergroups on actions.** A `covergroup { ... } xfer_cg;` written
inside an action is an inline covergroup instance: it sees the action's
fields by name and is sampled each time the action runs.

**Coverpoints and bins.** `cp_words : coverpoint words { bins small =
[4..7]; ... }` names a coverpoint and its bins: value ranges that count
as one. `bins ch[] = [0..3];` makes one bin per value. A coverpoint with
no bins (`cp_src : coverpoint src_sel;`) gets an automatic bin for each
value of its field; for a one-bit field, two.

**Crosses.** `x_ports : cross cp_src, cp_dst;` counts each combination of
the two coverpoints' bins: here the four RAM-to-RAM pairs.

**Extending an action.** `extend action xfer { ... }` adds members to an
action defined elsewhere. Lab 10's `xfer.pss` stays as it is; the lab
adds the covergroup from its own file.

**The `pssc cov` commands.** `from-trace` bins one run's trace into a
coverage file, `merge` adds files from several runs, `report` scores the
result and `gaps` lists the bins still empty.

In the PSS standard (LRM), see the chapter on coverage specification:
covergroups, coverpoints, bins and crosses, and inline covergroups.

## How the lab goes

1. Read `cov.pss`: the covergroup on `xfer`.
2. Read `scenarios.pss`: four transfers with everything but the tag left
   to the solver.
3. Run the case with seed 1, then the coverage task: the score is below
   the goal and two bins are missing.
4. Run seed 2 and the coverage task again: the merged report reaches the
   goal.
5. Exercise: write the cross.

```{mermaid}
flowchart LR
  sim["cov case<br/>(seed N)"]:::uvm
  trace["trace<br/>traces/*.pstrace"]:::gen
  seed["seedN.json<br/>seedN.cdb"]:::gen
  all["all.json<br/>all.cdb"]:::gen
  out["report.txt<br/>gaps.txt"]:::pss
  sim --> trace -- "pssc cov from-trace" --> seed
  seed -- "pssc cov merge<br/>(every seed so far)" --> all
  all -- "pssc cov report / gaps" --> out
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The diagram shows the files the `cov` task writes: each seed's trace becomes a per-seed database, the seeds so far are merged, and the report and gaps come from the merge.

## What you'll see

`rundir/lab12.cov/gaps.txt` after seed 1:

```text
covergroup xfer::xfer_cg.cp_ch: bins not covered: ch[3]
covergroup xfer::xfer_cg.x_ports: bins not covered: <auto[0],auto[0]>
```

Seed 1's four transfers never locked channel 3 and never copied from
if0's RAM to if0's. After seed 2 the merged report scores `xfer_cg` at
100% and the gaps file is empty of covergroup bins.

## What's still manual

Every run so far has been a UVM simulation, with the model driving the
DMA's registers from the bench. The same scenario could run as C on the
target's own processor, or on the host against a model of the DMA.
[Lab 13](../13-portability/index.md) takes one scenario to three places:
the UVM bench, a C program built and run on the host, and a freestanding
C build for an embedded core.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
