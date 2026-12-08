# Lab 13: Portability

## The point

Labs 01 to 12 ran every scenario in a UVM simulation, with the model
driving the DMA's registers from the bench. A firmware test of the same
DMA is usually a second program, written by hand in C. Lab 13 takes one
scenario to three places without changing its PSS: the UVM bench, a C
program built and run on the host against a model of the DMA, and
freestanding C for an embedded core.

What it shows: **a scenario written against the register model names no
bench, so `pssc` can generate it as C, and the C needs only four
functions from the platform under it.**

## Before and after

Before, the bench test was a UVM sequence and the firmware test was C,
each with its own register writes, poll loop and choice of channel and
size, kept in step by hand. After, one PSS file is the scenario, and the
C is generated from it.

::::{tab-set}

:::{tab-item} Before: a firmware test by hand
A sketch (no such file is in the repository):

```c
/* The same transfers as the UVM sequence, picked and written again. */
static void copy(int ch, uint32_t src, uint32_t dst, uint32_t words) {
    volatile uint32_t *bank = (uint32_t *)(DMA_BASE + 0x20 * (ch + 1));
    bank[1] = words;              /* SZ */
    bank[2] = src;                /* ADR0 */
    bank[4] = dst;                /* ADR1 */
    bank[0] = 0x19;               /* CSR: CH_EN | INC_DST | INC_SRC */
    while ((bank[0] & 0x800) == 0)
        ;                         /* DONE */
}

int main(void) {
    copy(1, 0x190, 0x1260, 8);    /* values chosen by whoever wrote it */
    copy(2, 0xb80, 0x1260, 9);
    copy(2, 0x040, 0x1c10, 6);
    return 0;
}
```
:::

:::{tab-item} After: the register sequence, once
```{literalinclude} ../../../labs/13-portability/pss/pss_top/actions/port.pss
:language: pss
:lines: 23-39
```
:::

:::{tab-item} After: the transfer and the scenario
```{literalinclude} ../../../labs/13-portability/pss/pss_top/actions/port.pss
:language: pss
:lines: 41-66
```
:::

::::

| | By hand | Lab 13 |
|---|---|---|
| The register sequence | written in the UVM sequence and again in C | `copy`, a function on `pss_top`, once |
| Channel, size, addresses | picked by hand in each | `rand` fields with constraints |
| Register addresses | a header kept in step with the RTL | the register model from the SystemRDL |
| What the C target supplies | the whole test | `pssc_mem_read32`, `pssc_mem_write32`, `pssc_message`, `pssc_fatal` |

## The construct, explained

**Component functions.** `copy(...)` is a component function, as in
[lab 04](../04-sequences/index.md#the-construct-explained), called as
`comp.copy(...)`.

**Whole-value register access.** `dma.regs.bank[ch].sz.write_val(words)`
and `.read_val()` read and write a register as one value. Each target
turns them into its own access: a bus transaction on the bench, a call
to `pssc_mem_write32`/`pssc_mem_read32` in C.

**Targets.** `pssc compile -t c-host` generates C for a program built and
run on the host; `-t c-embedded` generates C for a bare-metal core. The
generated code calls the platform through a few functions declared in
the headers it writes beside the C (`pssc_env.h`, `pssc_mem_fn.h`); the
platform supplies them.

**Where the random values are picked.** On the bench, pssvm solves each
`xfer`'s fields as the scenario runs. For c-host, the generated
`pssc_solve.c` solves them when the program starts, from the seed it is
given. For c-embedded, `pssc` solves them while generating, and the C
holds the chosen values as constants. All three keep the constraints
(channel 1, then 2, then any; aligned addresses in range); the values
differ.

In the PSS standard (LRM), see the chapters on functions (functions
with procedural bodies), procedural statements, and the register model
(`reg_c`'s `read_val`/`write_val`).

## How the lab goes

1. Read `port.pss`: `copy`, `xfer` and `port`.
2. Run the scenario on the UVM bench.
3. Run it as C on the host: the model of the DMA prints every register
   access.
4. Build it as freestanding C and read what it needs from the platform.
5. Exercise: write `port`'s activity.

```{mermaid}
flowchart LR
  pss["port.pss<br/>+ register model"]:::pss
  img["pssc build<br/>image"]:::gen
  uvm["UVM bench<br/>(pssvm)"]:::uvm
  host["pssc compile -t c-host<br/>+ dma_bus.c"]:::gen
  emb["pssc compile -t c-embedded<br/>-ffreestanding"]:::gen
  dut["the DMA RTL"]:::dut
  pss --> img --> uvm --> dut
  pss --> host --> hrun["run on the host<br/>run.log"]:::gen
  pss --> emb --> needs["needs.txt<br/>run.log"]:::gen
  classDef pss fill:#d9ead3,stroke:#393
  classDef gen fill:#fff2cc,stroke:#a80
  classDef uvm fill:#cfe2f3,stroke:#36a
  classDef dut fill:#f4cccc,stroke:#a33
```

The diagram shows one model taking three routes: the image the UVM bench runs against the RTL, a C program on the host with a model of the bus, and freestanding C that lists what it needs from the platform.

## What you'll see

The bench's log and the C program's output carry the same messages; the
C run also shows each register access its model of the DMA saw:

```text
port: xfer ch1 words=8 src=0x190 dst=0x1260
BUS W 0x10000044 0x00000008
BUS W 0x10000048 0x00000190
BUS W 0x10000050 0x00001260
BUS W 0x10000040 0x00000019
BUS R 0x10000040 0x00000019
BUS R 0x10000040 0x00000818
port: ch1 done
```

And the freestanding build needs four functions and no C library:

```text
pssc_fatal
pssc_mem_read32
pssc_mem_write32
pssc_message
```

## What's still manual

The scenario polls, so it ran unchanged everywhere. A real system test
waits on interrupts, runs on more than one engine at once, and checks the
data each transfer moved. [Lab 14](../14-system/index.md) puts the DMA in
a system bench with two engines and runs a scenario across both.

```{button-ref} hands-on
:color: primary
:class: sd-rounded-pill

Start the hands-on →
```

```{toctree}
:hidden:

hands-on
```
