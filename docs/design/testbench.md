# The UVM bench

The labs run on one UVM bench, in {src}`platform/uvm/`. It is an ordinary
bench: a WISHBONE agent drives the DMA's register port through a generated
register model, two RAMs sit on the DMA's master ports, and a scoreboard
checks the copies. No lab adds SystemVerilog to it. A lab adds PSS, and the
bench runs it through one generic sequence, `pss_run_vseq`.

## The pieces

```{mermaid}
:caption: The bench. Red is the DUT, blue is UVM/SV, green is PSS, yellow is generated.

flowchart TB
  subgraph hdl["hdl_top (modules)"]
    host["wb_initiator_xtor u_host"]:::uvm
    dut["wb_dma_top dut"]:::dut
    ram0["wb_ram_slv u_ram0"]:::uvm
    ram1["wb_ram_slv u_ram1"]:::uvm
    irq["wb_dma_irq_if u_irq"]:::uvm
    host -- WB0 slave --> dut
    dut -- IF0 master --> ram0
    dut -- IF1 master --> ram1
    dut -- inta/intb --> irq
  end
  subgraph hvl["hvl_top: run_test()"]
    subgraph test["wb_dma_base_test (+SEQ=...)"]
      subgraph env["wb_dma_env"]
        init["m_init: fwvip_wb_initiator"]:::uvm
        ral["ral: generated register model"]:::gen
        mem["mem: RAM backdoor"]:::uvm
        sb["sb: scoreboard"]:::uvm
      end
      vseq["a wb_dma_vseq<br/>(hand-written, or pss_run_vseq)"]:::uvm
    end
    img["PSS image (.zbc)"]:::pss
  end
  vseq --> ral --> init --> host
  vseq --> mem -. peek/poke .-> ram0
  mem -.-> ram1
  img --> vseq
  irq -. inta .-> vseq
  classDef dut fill:#f4cccc,stroke:#a33
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
```

What each piece does:

- **`hdl_top`** ({src}`platform/uvm/tb/hdl_top.sv`) instantiates the DUT,
  a WISHBONE initiator transactor on its register port, a zero-wait-state
  RAM on each master port, and an interface that carries the interrupt pins
  to the class side. See [the DMA](dma.md) for the DUT itself.
- **`hvl_top`** ({src}`platform/uvm/tb/hvl_top.sv`) only puts the virtual
  interfaces into the config database (`ram0`, `ram1`, `irq`) and calls
  `run_test()`.
- **`wb_dma_base_test`** builds the env and runs the virtual sequence named
  by `+SEQ=<type>`. A new scenario is a new vseq, not a new test class.
- **`wb_dma_env`** ({src}`platform/uvm/env/wb_dma_env.svh`) holds four
  pieces:

```{literalinclude} ../../platform/uvm/env/wb_dma_env.svh
:language: systemverilog
:start-at: "// Four pieces"
:lines: 1-9
```

- **The scoreboard** checks two things at the end of a transfer: the
  destination holds the source, word for word (through the backdoor), and
  the expected number of channels reported completion. It has no bus
  monitor, so it does not check the order of transfers or the arbitration.

## Before PSS: a hand-written sequence

The bench ships three hand-written scenarios: `wb_dma_sw_copy_vseq`,
`wb_dma_arb_vseq` and `wb_dma_err_vseq`. They are what the labs start from:
the same device work, written as SV. One copy on channel 0 looks like this:

```{literalinclude} ../../platform/uvm/tests/wb_dma_sw_copy_seq.svh
:language: systemverilog
:start-at: "    task body();"
:end-before: "endclass"
```

The helpers (`route_interrupts`, `program_channel`, `arm`,
`await_completion`) are in {src}`platform/uvm/tests/wb_dma_base_seq.svh`;
they access the registers through the RAL. `await_completion` polls
`INT_SRC` until the channel's bit is set, then reads the channel's CSR once
for the cause. The vseq around it decides everything
else by hand: the loop over interface modes, sizes and chunk sizes, which
memory to fill and clear, and when to check.

## With PSS: one generic sequence

`pss_run_vseq` ({src}`platform/uvm/tests/pss_run_vseq.svh`) knows nothing
about any lab. It loads the PSS image named by `+pssvm.img`, connects it to
the bench, and runs the actions named by `+pssvm.run`, in order:

```{literalinclude} ../../platform/uvm/tests/pss_run_vseq.svh
:language: systemverilog
:start-at: "        vm.runs(runs);"
:end-before: "        disable fork;"
```

The contrast the labs build on:

````{tab-set}
```{tab-item} Hand-written vseq
- The scenario is SV code in the bench: values, order, channel, buffers.
- A new scenario means new SV and a recompile.
- Completion is found by polling `INT_SRC_A/B` through the RAL; the
  interrupt pins are not used.
```
```{tab-item} pss_run_vseq
- The scenario is a PSS action in the lab; the bench is unchanged.
- A new scenario is a new image, or another `+pssvm.run=<action>`.
- While `inta` is high the vseq calls the model's `notify_irq`; the model
  decides what an interrupt means.
```
````

How the image is built and how its register accesses reach the bus is on
the next page, [How PSS gets into the bench](pss-in-bench.md).
