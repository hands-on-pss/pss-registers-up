# Lab 10: Memory

## Goal

Let the tool choose where each transfer's buffers go. This lab describes
the bench's two data RAMs once, as an address space, and has each transfer
claim a source and a destination buffer from it. The solver picks
addresses that fit in the RAM, are aligned, and do not overlap any other
buffer in use at the same time. A trait on each region says which DMA
port reaches it, so a transfer that reads through if1 gets a source in
if1's RAM. The lab introduces `transparent_addr_space_c`, regions and
`add_region`, address traits, `transparent_addr_claim_s`,
`make_handle_from_claim`, `addr_value` and `write_struct`, and ends with a
descriptor list whose descriptors are claims of their own.

## What's manual now

In lab 09 each channel copied a fixed block: 0x100 * ch to
0x1000 + 0x100 * ch. Someone chose those numbers so that four channels
would not overlap. Longer transfers, transfers on the other port, or a
descriptor list would each need more numbers chosen by hand. In a UVM
bench this is a memory allocator the test writer writes or hard-coded
addresses in each sequence. In PSS each action states how much memory it
needs and where that memory must be, and the tool chooses the addresses.

## The code

- Lab 08's [dma.pss](../../labs/08-resources/pss/pss_top/actions/dma.pss)
  is used as it is (the `lab8-src` file set in
  [labs/10-memory/flow.yaml](../../labs/10-memory/flow.yaml)): the channel and
  `PAUSE` pools and `notify_irq`.
- [labs/10-memory/pss/pss_top/actions/mem.pss](../../labs/10-memory/pss/pss_top/actions/mem.pss):
  - `struct mem_trait_s : addr_trait_s { rand bit port; }`: what sets one
    region apart from the other, which DMA master port (interface) reaches
    it.
  - `transparent_addr_space_c<mem_trait_s> mem;` with two regions added in
    `exec init_down`: `m0` at 0x0000..0x7fff with `port = 0` (if0's RAM)
    and `m1` at 0x8000..0xffff with `port = 1` (if1's RAM). This is the
    map the bench uses (lab 02).
  - `dma_addr(h)`: the address the DMA uses for a model address. Each RAM
    is at 0 on its own port, so it is `addr_value(h) & 0x7fff`.
  - `start_on`: lab 08's `start_copy` with the ports. CSR `SRC_SEL` and
    `DST_SEL` pick the interface the channel reads and writes through.
  - `route`: send all four channels' interrupts to `inta`.
- [labs/10-memory/pss/pss_top/actions/xfer.pss](../../labs/10-memory/pss/pss_top/actions/xfer.pss):
  `xfer` has `rand transparent_addr_claim_s<mem_trait_s> src_buf, dst_buf`
  and `rand bit src_sel, dst_sel`. Its constraints set each claim's
  `size` (`words * 4`) and `alignment` (4), and tie its trait to the port:
  `src_buf.trait.port == src_sel;`. The body turns each claim into a handle
  (`make_handle_from_claim`), fills the source with `write32`, starts the
  channel at the handles' DMA addresses, waits for the interrupt, and reads
  the destination back. It logs `bad=0` when every word arrived.
- [labs/10-memory/pss/pss_top/actions/desc.pss](../../labs/10-memory/pss/pss_top/actions/desc.pss):
  a descriptor as a packed struct (`desc_s`: `DESC_CSR`, `ADR0`, `ADR1`,
  `NEXT`, after the RTL's `wb_dma_de.v`). `list_xfer` claims three 16-byte,
  16-aligned descriptors on port 0 (the engine fetches descriptors through
  if0), a source and a destination. `put_desc` writes each descriptor with
  `write_struct`; each one's `NEXT` is the DMA address of the next claim,
  and the last sets EOL. The channel gets the first descriptor's address in
  `CHn_DESC` and `USE_ED` in its CSR.
- [labs/10-memory/pss/pss_top/actions/scenarios.pss](../../labs/10-memory/pss/pss_top/actions/scenarios.pss):
  - `claims`: four transfers in a `parallel`, all within if0's RAM.
  - `traits`: in a `parallel`, if0 to if1, if1 to if0, and if1 to if1.
  - `desc_list`: one `list_xfer`.

A claim is live for as long as the action that holds it. Claims of
actions that may run at the same time never overlap; the solver places
them together.

## Run it

To run this lab on its own, from its folder:
`cd labs/10-memory && direnv exec ../.. dfm run tests -u log`. It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/10-memory/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab10.tests -u log                 # three cases, seed 1 (C engine)
direnv exec . dfm run lab10.tests -f -u log -D seed=2    # another seed (-f: rerun the cases)
direnv exec . dfm run lab10.tests -u log -D engine=py    # on pssc's Python VM
```

The cases write `rundir/lab10.cases.claims_0/sim.log`,
`...traits_1/sim.log` and `...desc_list_2/sim.log`.

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab10.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/08-resources/pss/pss_top/actions/dma.pss \
    labs/10-memory/pss/pss_top/actions/mem.pss \
    labs/10-memory/pss/pss_top/actions/xfer.pss \
    labs/10-memory/pss/pss_top/actions/desc.pss \
    labs/10-memory/pss/pss_top/actions/scenarios.pss --root pss_top --api \
    --image rundir/lab10.img/pss_top.zbc --export-action pss_top::claims \
    --export-action pss_top::traits --export-action pss_top::desc_list
```

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab10.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/10-memory/rundir/lab10.img/`.

## What to observe

- **Addresses the solver chose.**
  `grep -o "PSSVM-MSG.*" rundir/lab10.cases.claims_0/sim.log`,
  with seed 1:

  ```
  xfer 1: ch2 words=12 src=0x4c4 (if0) dst=0x439c (if0)
  xfer 2: ch1 words=5 src=0x30e8 (if0) dst=0x3b88 (if0)
  xfer 3: ch3 words=8 src=0x1f3c (if0) dst=0x1920 (if0)
  xfer 4: ch0 words=4 src=0x1fbc (if0) dst=0x19f8 (if0)
  xfer 4: ch0 checked bad=0
  ...
  ```

  Eight buffers, all in 0x0000..0x7fff, word-aligned, and none overlapping
  another (for example `xfer 3`'s destination 0x1920..0x193f ends below
  `xfer 4`'s at 0x19f8). Every transfer reads back `bad=0`. Seed 2 places
  them elsewhere.
- **Source and destination per interface.** In
  `rundir/lab10.cases.traits_1/sim.log`, seed 1:

  ```
  xfer 1: ch2 words=7 src=0x5be0 (if0) dst=0xcf18 (if1)
  xfer 2: ch1 words=4 src=0x8888 (if1) dst=0x7900 (if0)
  xfer 3: ch3 words=15 src=0x9d14 (if1) dst=0xfa04 (if1)
  ```

  Every buffer on if1 is at 0x8000 or above, in if1's RAM. The scenario
  never wrote an address: it set `src_sel` and `dst_sel`, and the trait
  constraint put each claim in the region whose `port` matches. The
  channel gets `addr & 0x7fff` with `SRC_SEL`/`DST_SEL` set to match.
- **The descriptor list in memory.** In
  `rundir/lab10.cases.desc_list_2/sim.log`, seed 1:

  ```
  list_xfer: ch2 words=12 src=0x743c (if0) dst=0x5af4 (if0)
  desc @0x2a80: adr0=0x743c adr1=0x5af4 words=5 next=0x970 eol=0
  desc @0x970: adr0=0x7450 adr1=0x5b08 words=6 next=0x20e0 eol=0
  desc @0x20e0: adr0=0x7468 adr1=0x5b20 words=1 next=0x0 eol=1
  list_xfer: ch2 checked words=12 bad=0
  ```

  Three descriptors at addresses the solver chose, each 16-aligned. Each
  one's `next` is the address of the following one, and the three pieces
  cover the 12 words. With seed 2 the source and destination are in if1's
  RAM (the descriptors stay in if0's).

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/10-memory -o rundir/start/10-memory
```

In the starting point, the third transfer in `traits` (in
`scenarios.pss`) is replaced with
`// TODO: a third transfer (tag 3) that stays in if1's RAM`.
Write it, put your `scenarios.pss` in place of the lab's, and run
`dfm run lab10.tests` again. Your answer is right when all three cases
pass, and the `traits` log shows `xfer 3` with both buffers at 0x8000 or
above and `bad=0`.

## What's still manual

The test still fills each source buffer and checks each destination in
the transfer's own body. A transfer that should copy data another action
produced cannot say so: the scenario would have to put the two in order
and pass the address along. Lab 11 makes the buffer a flow object that
one action outputs and another inputs, and the tool infers the producer.
