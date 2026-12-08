# How PSS gets into the bench

The bench is built once. A lab's PSS reaches it as a compiled **image**
(a `.zbc` file), loaded at run time, and the action to run is named on
the command line. No lab adds SystemVerilog, and changing a lab's PSS
rebuilds the image, not the simulator.

## The build

One register description feeds both sides: PeakRDL turns
{src}`platform/rdl/wb_dma.rdl` into the UVM register model the bench
drives, and into a PSS register package the model is written against.
`pssc build` then compiles that package, the platform's PSS and the lab's
PSS into the image.

```{mermaid}
flowchart LR
  rdl["platform/rdl/*.rdl"]:::src
  ral["wb_dma_ral_pkg.sv<br/>(UVM RAL)"]:::gen
  regs["wb_dma_regs_pkg.pss<br/>+ _top.pss"]:::gen
  plat["platform/pss/pss_top.pss"]:::pss
  lab["labs/NN/pss/**/*.pss"]:::pss
  build["pssc build<br/>--export-action"]:::gen
  img["pss_top.zbc<br/>(lab image)"]:::gen
  api["pssc sv-api<br/>pss_top_rt_pkg.sv"]:::gen
  bench["bench build<br/>(simv, once)"]:::uvm
  run["simulation<br/>+pssvm.img +pssvm.run"]:::uvm

  rdl -- "peakrdl uvm" --> ral --> bench
  rdl -- "peakrdl pss" --> regs --> build
  plat --> build
  lab --> build --> img --> run
  plat -- "platform PSS alone" --> api --> bench --> run

  classDef src fill:#eeeeee,stroke:#666
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
```

The pieces:

- **The register package.** The `pss-regs` task in
  {src}`platform/rdl/flow.yaml` runs PeakRDL's PSS exporter with
  `--emit-top`, so the register block is bound at base address
  `0x10000000`. A case tells the bench the same base with
  `+wb_dma.pss_reg_base`.
- **The platform's PSS.** {src}`platform/pss/pss_top.pss` declares the root
  component and nothing else. Labs add their actions to it with
  `extend component pss_top`:

  ```{literalinclude} ../../platform/pss/pss_top.pss
  :language: pss
  :start-at: "component pss_top {"
  ```

- **The bench's typed package.** `pssc sv-api` of an image built from the
  platform's PSS alone gives `pss_top_rt_pkg`, which the bench compiles.
  Because it holds only what the platform declares, every lab image built
  on the same platform PSS and register package loads into the same bench.
  An image built with other imports is refused when the bench connects to
  it (`pss_top_rt::create`).
- **The lab's image.** `pssc build` of the register package, the platform's
  PSS and the lab's files. The lab's `flow.yaml` lists the actions the
  bench may call (`exports:`); each becomes an `--export-action`.

The command dv-flow runs for Lab 01, from
`labs/01-hello/rundir/lab01.img/commands.sh` (paths shortened):

```sh
pssc build wb_dma_regs_pkg.pss wb_dma_regs_pkg_top.pss \
    platform/pss/pss_top.pss labs/01-hello/pss/pss_top/actions/entry_a.pss \
    --root pss_top --api --image pss_top.zbc \
    --export-action pss_top::entry_a
```

The task that builds it is `PssvmImage` in
{src}`platform/uvm/pssvm_tasks.py`:

```{literalinclude} ../../platform/uvm/pssvm_tasks.py
:language: python
:start-at: '    argv = ["-m", "pssc", "build", *srcs, "--root", root, "--api",'
:end-before: "    cmdlog.start(rundir)"
```

The task runs pssc as `python -m pssc`, which is the same program as the
`pssc` command on your PATH.

Its output is the `+pssvm.img=<file>` plusarg the case passes to the
simulator.

## The engine

The image runs inside the simulator on one of two engines, chosen with the
`engine` knob of the platform package (`dfm run tests -D engine=py`):

| `engine` | What runs the image |
|---|---|
| `c` (default) | pssc's C engine, linked into the simulator over DPI-C. No Python in the simulation. |
| `py` | pssc's Python VM, embedded in the simulator through pyhdl-if. |

The labs behave the same on both. The `pssvm-rt` task
(`PssvmRuntime` in {src}`platform/uvm/pssvm_tasks.py`) gives the bench the
runtime files for the engine chosen.

```{note}
The header comment of `pss_run_vseq.svh` still says the image runs in
pssc's Python VM. That was the first engine; the default is now the C
engine.
```

## The run

A lab case runs `wb_dma_base_test` with `+SEQ=pss_run_vseq`. The vseq loads
the image, connects it to the bench through `wb_dma_pss_imp`, and runs each
action named in `+pssvm.run`. When the model writes a register, the write
goes through the UVM register model to the DUT; when the DMA raises its
interrupt, the vseq calls the model's `notify_irq`, which wakes the action
waiting for it.

```{mermaid}
sequenceDiagram
  participant T as UVM test
  participant V as pss_run_vseq
  participant E as engine (C or Python)
  participant A as action exec
  participant R as RAL (wb_dma_regs)
  participant D as DUT (wb_dma)
  T->>V: start (+SEQ=pss_run_vseq)
  V->>E: pssvm::load() (+pssvm.img)
  V->>E: pss_top_rt::create(vm, imp)
  V->>E: traverse(action) (+pssvm.run)
  E->>A: exec body
  A->>V: write32(addr, data)
  V->>R: reg.write()
  R->>D: Wishbone write
  D-->>V: inta rises
  V->>E: call_irq("notify_irq")
  E-->>A: wakes the waiting action
  A-->>E: done
  E-->>V: traverse returns
```

The model's view of memory is one address space. `wb_dma_pss_imp` decodes
each access: an address at or above the register base is a register,
found in the RAL by offset; an address in the two data RAMs is a
backdoor peek or poke:

```{literalinclude} ../../platform/uvm/tests/pss_run_vseq.svh
:language: systemverilog
:start-at: "    virtual task write32(addr_handle_t addr, bit [31:0] data);"
:end-before: "    virtual task read32("
```

The interrupt side runs beside the actions:

```{literalinclude} ../../platform/uvm/tests/pss_run_vseq.svh
:language: systemverilog
:start-at: "        forever begin"
:end-before: "    // The bench side of the model;"
```
