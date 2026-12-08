# Lab 13: Portability: hands-on

## Goal

Run one scenario in three places without changing its PSS: on the UVM
bench, as a C program built and run on the host, and as freestanding C
for an embedded core. The scenario programs a DMA channel through the
register model, polls DONE, and does that for three random transfers.
The lab introduces `pssc compile -t c-host` and `-t c-embedded`, the
generated C, and the seam a platform supplies: register access, messages
and a fatal-error hook. Why, and what the constructs are:
[the lab's description](index.md).

## What's manual now

Labs 01 to 12 ran every scenario in UVM, with the model driving the
DMA's registers from the bench. A firmware test of the same DMA is a
second program, written by hand in C: the same register writes, the same
poll loop, the same choice of channel and sizes, kept in step with the
UVM sequence by whoever remembers to. Here the C is generated from the
same PSS the bench ran ([before and after](index.md#before-and-after)).

## The code

**The scenario.** `labs/13-portability/pss/pss_top/actions/port.pss`, the
lab's only PSS file. `copy`, a function on `pss_top`, writes the
channel's SZ, ADR0, ADR1 and CSR (`0x19`: CH_EN, INC_DST, INC_SRC), then
reads CSR until DONE (bit 11) is set:

```{literalinclude} ../../../labs/13-portability/pss/pss_top/actions/port.pss
:language: pss
:lines: 23-39
```

`xfer` has a random `ch` (1-3), `words` (1-16), `src` and `dst` (16-byte
aligned, in the bench's RAM); its body prints the fields and calls
`copy`. `port` runs a transfer on channel 1, one on channel 2 and one on
any channel:

```{literalinclude} ../../../labs/13-portability/pss/pss_top/actions/port.pss
:language: pss
:lines: 41-66
```

It uses only what all three targets support: whole-value register reads
and writes, a loop, `message()` and constrained `rand` fields.

**The lab's build.** `labs/13-portability/flow.yaml`: the UVM case
`port` (`platform.Case`), and the tasks `c-host` and `c-embedded`
(`platform.CRun`, in `platform/lab_tasks.py`). `c` runs both.

**The platform's side of the seam.** The lab writes no C.
`platform/c/dma_bus.c` models the DMA's channel registers behind
`pssc_mem_write32`/`pssc_mem_read32` (a channel reports DONE on the
second CSR read after it starts) and prints every access.
`platform/c/embedded_main.c` stands in for a bare-metal platform's
`main`, `pssc_message` and `pssc_fatal`:

```{literalinclude} ../../../platform/c/embedded_main.c
:language: c
:lines: 8-20
```

## Run it

From the lab's folder:

```sh
cd labs/13-portability
dfm run tests                   # the UVM case, seed 1
dfm run c-host                  # generate, build and run on the host
dfm run c-embedded              # generate freestanding C, list its needs, run it
```

The case writes `rundir/lab13.cases.port_0/sim.log`; the C tasks write
`gen/`, `cc.log` and `run.log` in `rundir/lab13.c-host/` and
`rundir/lab13.c-embedded/`, and c-embedded also `needs.txt`. The test
run ends with the suite report:

```text
╭───────────────────────────── Tests (1/1 passed) ─────────────────────────────╮
│ all 1 passed                                                                 │
```

`-D seed=2` picks another seed for `tests` and `c-host`. The c-host run
also works without dfm, as plain make (the Makefile's comment lists its
four stages):

```sh
make -C labs/13-portability            # from the root, in the venv: build/run.log
make -C labs/13-portability SEED=2
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab13.img/`.
From the lab's folder:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss \
    ../../platform/pss/pss_top.pss pss/pss_top/actions/port.pss \
    --root pss_top --api --image rundir/lab13.img/pss_top.zbc \
    --export-action pss_top::port
```

That image is what the UVM case runs. The C targets do not use it: each
C task runs `pssc compile -t c-host` (or `-t c-embedded`) `--root-action
pss_top::port -o gen` on the same PSS files, then gcc, then `./run 1`.
dfm writes those lines to `commands.sh` in `rundir/lab13.c-host/` and
`rundir/lab13.c-embedded/`; the Makefile under Run it is the c-host one
written out by hand.

## What to observe

- **The same scenario's output.** In `sim.log` (UVM, seed 1):

  ```sh
  grep -o "PSSVM-MSG.*" rundir/lab13.cases.port_0/sim.log
  ```

  ```text
  PSSVM-MSG: port: xfer ch1 words=12 src=0xc10 dst=0x1990
  PSSVM-MSG: port: ch1 done
  PSSVM-MSG: port: xfer ch2 words=14 src=0x2f0 dst=0x1a20
  PSSVM-MSG: port: ch2 done
  PSSVM-MSG: port: xfer ch3 words=14 src=0x9e0 dst=0x13e0
  PSSVM-MSG: port: ch3 done
  ```

  and in `rundir/lab13.c-host/run.log`, with each register access the
  model saw:

  ```text
  port: xfer ch1 words=8 src=0x190 dst=0x1260
  BUS W 0x10000044 0x00000008      <- bank[1].sz
  BUS W 0x10000048 0x00000190      <- bank[1].adr0
  BUS W 0x10000050 0x00001260      <- bank[1].adr1
  BUS W 0x10000040 0x00000019      <- bank[1].csr: start
  BUS R 0x10000040 0x00000019
  BUS R 0x10000040 0x00000818      <- DONE
  port: ch1 done
  ```

  (The `<-` notes are added here.) Same messages, same register
  sequence, same constraints. The values differ: each target picks them
  its own way, so a seed picks a different legal transfer in each, but
  channels 1 and 2 always come first. Seed 1's three transfers: ch1, ch2,
  ch3 on the bench; ch1, ch2, ch2 in c-host and in c-embedded. Seed 2 on
  the bench: ch1, ch2, ch1.

- **The generated C.** `rundir/lab13.c-host/gen/pss_top.c` holds `copy`
  as a C function on the component, and the register model as a struct
  the code indexes by channel:

  ```c
  uint32_t pss_top_copy(pss_top *_self, uint32_t ch, uint32_t src, uint32_t dst, uint32_t words) {
      uint32_t csr = 0;
      pssc_write32(&_self->dma.regs->bank[ch].sz, words);
      pssc_write32(&_self->dma.regs->bank[ch].adr0, src);
      pssc_write32(&_self->dma.regs->bank[ch].adr1, dst);
      pssc_write32(&_self->dma.regs->bank[ch].csr, 25);
      csr = pssc_read32(&_self->dma.regs->bank[ch].csr);
      while ((csr & 2048) == 0) {
          csr = pssc_read32(&_self->dma.regs->bank[ch].csr);
      }
      return csr;
  }
  ```

  `pss_top__port.c` is the activity, `main.c` the entry. c-host also has
  `pssc_solve.c`, which solves the `xfer`s' fields when the program
  starts, from the seed on its command line (`./run 1`). c-embedded has no
  solver: `pssc` picked the values while generating, and its
  `pss_top__port.c` holds them as constants (`xfer0__ch = 1;
  xfer0__words = 9;`).

- **The seam.** `rundir/lab13.c-embedded/needs.txt` is `nm -u` of the
  generated C compiled with `-ffreestanding -Werror`, less the runtime:

  ```text
  pssc_fatal
  pssc_mem_read32
  pssc_mem_write32
  pssc_message
  ```

  No libc: these four are all a bare-metal platform writes to run the
  scenario. Here `dma_bus.c` and `embedded_main.c` supply them and the
  task links and runs the result on the host.

## Exercise

Make a starting copy of the lab, from the repository root:

```sh
python tools/mk-start.py labs/13-portability -o rundir/start/13-portability
```

In the copy, the body of `port`'s activity is replaced with
`// TODO: a transfer on channel 1, one on channel 2, then one on any
channel`. Write it, copy your `port.pss` over the lab's (or edit the
lab's file directly), and run the three commands above. Your answer is
right when the UVM case passes and both `run.log` files start with a
transfer on ch1, then one on ch2.

## What's still manual

The scenario polls, so it ran unchanged everywhere. A real system test
waits on interrupts, runs on more than one engine at once, and checks the
data each transfer moved. [Lab 14](../14-system/index.md) puts the DMA in
a system bench with two engines and runs a scenario across both.
