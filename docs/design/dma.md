# The DMA: wb_dma

Every lab drives one device: the OpenCores WISHBONE DMA/Bridge core,
`wb_dma_top`, used as unmodified Verilog RTL. It is small enough to read and
real enough to have the problems PSS is meant for: several channels that
compete for the bus, an interrupt per bank of channels, and registers that
must be written in the right order.

## The blocks

```{mermaid}
:caption: wb_dma as the bench builds it (platform/uvm/tb/hdl_top.sv). Red is the DUT, blue is the bench.

flowchart LR
  host["Host register port<br/>(UVM RAL / PSS)"]:::uvm
  subgraph dut["wb_dma_top (ch_count = 4)"]
    regs["Register file<br/>CSR, INT_MSK/SRC A,B<br/>4 channel banks"]:::dut
    ch["Channels 0..3<br/>(size, addresses, CSR state)"]:::dut
    arb["Priority arbiter<br/>(8 levels)"]:::dut
    de["DMA engine"]:::dut
    m0["IF0 master"]:::dut
    m1["IF1 master"]:::dut
    ints["inta / intb"]:::dut
  end
  ram0["wb_ram_slv u_ram0"]:::uvm
  ram1["wb_ram_slv u_ram1"]:::uvm
  irq["wb_dma_irq_if<br/>(to the class side)"]:::uvm
  host -- "WB0 slave" --> regs
  regs --> ch --> arb --> de
  de --> m0 -- WB --> ram0
  de --> m1 -- WB --> ram1
  ch --> ints --> irq
  classDef dut fill:#f4cccc,stroke:#a33
  classDef uvm fill:#cfe2f3,stroke:#36a
```

What to notice:

- **One register port, two memory ports.** Software reaches the DMA through
  the WISHBONE slave on interface 0 (interface 1's slave is tied off). The
  engine moves data through two WISHBONE masters, each with its own RAM.
  A channel's `SRC_SEL` and `DST_SEL` bits pick the master for each side.
- **Four channels, one engine.** The arbiter picks the next channel by its
  `PRIO` field. Labs 06, 08 and 09 run channels at once and set
  priorities.
- **Two interrupt pins.** Each pin has a mask (`INT_MSK_A`, `INT_MSK_B`) and
  a source register (`INT_SRC_A`, `INT_SRC_B`) with one bit per channel.
  The bench passes `inta` to the PSS model; `intb` is wired but unused.
- The hardware-handshake inputs (`dma_req_i`, `dma_nd_i`) are tied off, so
  every transfer in the labs is started by software.

The bench sets the channel count in two places that nothing checks against
each other: the RTL parameter and the register model's `NUM_CH`.

```{literalinclude} ../../platform/uvm/tb/hdl_top.sv
:language: systemverilog
:start-at: "    // ch_count MUST AGREE"
:end-before: "        .clk_i(clk)"
```

## The registers the labs use

The register map is written in SystemRDL in {src}`platform/rdl/`. From it
the build generates both the UVM register model and the PSS register
package, so the labs never type an address. The device is a global block
and four channel banks of 0x20 bytes each:

```{literalinclude} ../../platform/rdl/wb_dma.rdl
:language: text
:start-at: "    wb_dma_gcsr   csr"
:end-before: "};"
```

| Offset | Name (RDL) | What the labs do with it |
|--------|-----------|--------------------------|
| 0x00 | `csr` | Global pause; not used by the labs |
| 0x04 / 0x08 | `int_msk_a` / `int_msk_b` | Bit *n* lets channel *n* drive the pin |
| 0x0c / 0x10 | `int_src_a` / `int_src_b` | Bit *n*: channel *n* has a pending interrupt (masked) |
| 0x20 + 0x20·*n* | `bank[n]` | One channel's registers, below |

Inside a channel bank:

| Offset | Name | Fields the labs use |
|--------|------|---------------------|
| +0x00 | `csr` | `ch_en` [0], `dst_sel` [1], `src_sel` [2], `inc_dst` [3], `inc_src` [4], `use_ed` [7], `stop` [9], `busy` [10], `done` [11], `err` [12], `prio` [15:13], `ine_err` [17], `ine_done` [18], `int_err` [20], `int_done` [21] |
| +0x04 | `sz` | `tot_sz` [11:0] words in the transfer; `chk_sz` [24:16] |
| +0x08 | `adr0` | Source address |
| +0x0c | `am0` | Source address mask (reset 0xffff_fffc) |
| +0x10 | `adr1` | Destination address |
| +0x14 | `am1` | Destination address mask |
| +0x18 | `desc` | Address of an external descriptor (lab 10) |
| +0x1c | `swptr` | Circular-buffer pointer; not used |

Two behaviours matter in almost every lab:

- **Reading a channel's `csr` clears its interrupt bits** (`int_done`,
  `int_err`, `int_chk_done`), and with them the bit in `INT_SRC_*` and the
  pin. An interrupt handler must read the channel CSR, not only `INT_SRC`.
- **`done` and `err` are status**, set by the hardware. Software starts a
  channel by writing `ch_en`, then either polls `done` or waits for the
  interrupt.

## A transfer, step by step

Lab 04 writes this sequence as PSS functions. Here it is as messages between
software, the DMA and memory:

```{mermaid}
:caption: One copy on channel 1 with its done-interrupt enabled (lab 04, irq case).

sequenceDiagram
  participant SW as Software (PSS / UVM)
  participant DMA as wb_dma
  participant MEM as Memory (u_ram0/1)
  SW->>DMA: write INT_MSK_A = 0x2 (channel 1)
  SW->>DMA: write bank[1].sz = words
  SW->>DMA: write bank[1].adr0 = src, adr1 = dst
  SW->>DMA: write bank[1].csr: inc_src, inc_dst, ine_done, ch_en
  loop each word
    DMA->>MEM: read src
    DMA->>MEM: write dst
  end
  Note over DMA: done = 1, int_done = 1
  DMA-->>SW: inta rises
  SW->>DMA: read INT_SRC_A (bit 1 set)
  SW->>DMA: read bank[1].csr (clears int_done, inta falls)
```

The same steps in the lab's PSS: program and start a channel, then the
handler the bench calls while `inta` is high. Both are explained in
[lab 04](../labs/04-sequences/index.md#the-construct-explained).

```{literalinclude} ../../labs/04-sequences/pss/pss_top/actions/dma_seq.pss
:language: pss
:start-at: "    function void start_copy"
:end-before: "    // DONE is bit 11"
```

```{literalinclude} ../../labs/04-sequences/pss/pss_top/actions/dma_seq.pss
:language: pss
:start-at: "    function void notify_irq"
:lines: 1-10
```

Without the interrupt, software polls the channel's `csr` until `done`
(bit 11) is set; lab 04's poll case does that.

If a memory access fails (the bench's RAMs drive a WISHBONE error into the
master ports), the channel stops with `err` set instead of `done`, and
raises the interrupt if `ine_err` is set. From lab 05 on, the transfer
actions set `ine_err` along with `ine_done`.
