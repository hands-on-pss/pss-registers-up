# Lab 13: Portability

## Goal

Run one scenario in three places without changing its PSS: on the UVM
bench, as a C program built and run on the host, and as freestanding C
for an embedded core. The scenario programs a DMA channel through the
register model, polls DONE, and does that for three random transfers.
The lab introduces `pssc compile -t c-host` and `-t c-embedded`, the
generated C, and the seam a platform supplies: register access, messages
and a fatal-error hook.

## What's manual now

Labs 01 to 12 ran every scenario in UVM, with the model driving the
DMA's registers from the bench. A firmware test of the same DMA is a
second program, written by hand in C: the same register writes, the same
poll loop, the same choice of channel and sizes, kept in step with the
UVM sequence by whoever remembers to. Here the C is generated from the
same PSS the bench ran.

## The code

- [labs/13-portability/pss/pss_top/actions/port.pss](../../labs/13-portability/pss/pss_top/actions/port.pss):
  - `copy` (a component function): writes the channel's SZ, ADR0, ADR1
    and CSR (`0x19`: CH_EN, INC_DST, INC_SRC), then reads CSR until DONE
    (bit 11) is set.
  - `xfer`: random `ch` (1-3), `words` (1-16), `src` and `dst` (16-byte
    aligned, in the bench's RAM); its body prints the fields and calls
    `copy`.
  - `port`: a transfer on channel 1, one on channel 2, one on any
    channel.

  It uses only what all three targets support: whole-value register reads
  and writes, a loop, `message()` and constrained `rand` fields.
- [labs/13-portability/flow.yaml](../../labs/13-portability/flow.yaml):
  the UVM case `port` (`lab.Case`), and the tasks `c-host` and
  `c-embedded` (`lab.CRun`, platform/lab_tasks.py). `lab13.c` runs both.
- The host's side of the seam is the platform's, not the lab's:
  [platform/c/dma_bus.c](../../platform/c/dma_bus.c) models the DMA's
  channel registers behind `pssc_mem_write32`/`pssc_mem_read32` (a
  channel reports DONE on the second CSR read after it starts) and prints
  every access; [platform/c/embedded_main.c](../../platform/c/embedded_main.c)
  stands in for a bare-metal platform's `main`, `pssc_message` and
  `pssc_fatal`.

## Run it

To run this lab on its own, from its folder:
`cd labs/13-portability && direnv exec ../.. dfm run tests -u log` (and
`dfm run c-host`, `dfm run c-embedded`). It takes the same
`-D` options, builds its own bench the first time, and writes the paths below
under `labs/13-portability/` (see [Running a lab](README.md#running-a-lab)).

From the repo root:

```sh
direnv exec . dfm run lab13.tests -u log          # UVM, case port
direnv exec . dfm run lab13.c-host -u log         # generate, build, run on the host
direnv exec . dfm run lab13.c-embedded -u log     # freestanding build, nm -u, run
```

`-D seed=N` picks the seed for all three (`-f` to rerun the UVM case).
The UVM case writes `rundir/lab13.cases.port_0/sim.log`.
Each C task writes to `rundir/lab13.<task>/`: `gen/` (the
generated C), `gen.log` (the `pssc compile` line), `cc.log` (every gcc
line), `run` and `run.log`; `c-embedded` adds `needs.txt`.

The C task runs, in its rundir:

```sh
pssc compile -t c-host --root-action pss_top::port -o gen <regs .pss> platform/pss/pss_top.pss port.pss
gcc -c ... gen/*.c <zuspec-be-sw runtime> platform/c/dma_bus.c; gcc -o run ...
./run 1
```

The task also writes these lines, with real paths, to `commands.sh` in its
rundir. Without dfm at all, [labs/13-portability/Makefile](../../labs/13-portability/Makefile)
does the same four stages with plain make (register PSS from the RDL with
`peakrdl pss`, `pssc compile`, gcc, run) into `build/`:

```sh
cd labs/13-portability && direnv exec ../.. make    # build/run.log ends "port: ch2 done"
make clean all SEED=3                                # another seed
```

## Under the hood

The lab's image is one `pssc build`, which dfm runs in `rundir/lab13.img/`. With
the paths from the repo root:

```sh
pssc build rundir/platform.pss-regs/wb_dma_regs_pkg.pss \
    rundir/platform.pss-regs/wb_dma_regs_pkg_top.pss platform/pss/pss_top.pss \
    labs/13-portability/pss/pss_top/actions/port.pss --root pss_top --api \
    --image rundir/lab13.img/pss_top.zbc --export-action pss_top::port
```

The C program's `pssc compile` and gcc lines are under [Run it](#run-it).

`rundir/platform.pss-regs/` holds the register PSS that `peakrdl pss` makes from
`platform/rdl/`; the bench's SystemVerilog API is built once for every lab (see
[Under the hood](README.md#under-the-hood)).

dfm prints each command as it runs it and writes it to `commands.sh` in the
task's rundir, with paths relative to there: `cd rundir/lab13.img && direnv exec
../.. sh commands.sh` reruns them. Run from the lab's folder, the rundir is
`labs/13-portability/rundir/lab13.img/`.

## What to observe

- **The same scenario's output.** In `sim.log` (UVM, seed 1):

  ```
  PSSVM-MSG: port: xfer ch1 words=12 src=0xc10 dst=0x1990
  PSSVM-MSG: port: ch1 done
  PSSVM-MSG: port: xfer ch2 words=14 src=0x2f0 dst=0x1a20
  ...
  ** TEST PASSED **
  ```

  and in the c-host `run.log`, with each register access the model saw:

  ```
  port: xfer ch1 words=8 src=0x190 dst=0x1260
  BUS W 0x10000044 0x00000008      <- bank[1].sz
  BUS W 0x10000048 0x00000190      <- bank[1].adr0
  BUS W 0x10000050 0x00001260      <- bank[1].adr1
  BUS W 0x10000040 0x00000019      <- bank[1].csr: start
  BUS R 0x10000040 0x00000019
  BUS R 0x10000040 0x00000818      <- DONE
  port: ch1 done
  ```

  Same messages, same register sequence, same constraints. The values
  differ: each target has its own solver, so a seed picks a different
  legal transfer in each, but channels 1 and 2 always come first.
- **The generated C.** `gen/pss_top.c` holds `copy` as a C function on the
  component, the register model as a struct the code indexes by channel:

  ```c
  uint32_t pss_top_copy(pss_top *_self, uint32_t ch, uint32_t src, uint32_t dst, uint32_t words) {
      uint32_t csr = 0;
      pssc_write32(&_self->dma.regs->bank[ch].sz, words);
      ...
      while ((csr & 2048) == 0) {
          csr = pssc_read32(&_self->dma.regs->bank[ch].csr);
      }
      return csr;
  }
  ```

  `pss_top__port.c` is the activity; `main.c` (c-host) is the entry.
- **The seam.** `c-embedded`'s `needs.txt` is `nm -u` of the generated C
  compiled with `-ffreestanding -Werror`, less the runtime:

  ```
  pssc_fatal
  pssc_mem_read32
  pssc_mem_write32
  pssc_message
  ```

  No libc: these four are all a bare-metal platform writes to run the
  scenario. Here `dma_bus.c` and `embedded_main.c` supply them and the
  task links and runs the result on the host.

## Exercise

```sh
packages/python/bin/python tools/mk-start.py labs/13-portability -o rundir/start/13-portability
```

In the starting point, the body of `port`'s activity is replaced with
`// TODO: a transfer on channel 1, one on channel 2, then one on any
channel`. Write it, put your `port.pss` in place of the lab's, and run the
three commands above. Your answer is right when the UVM case passes and
both `run.log` files start with a transfer on ch1, then one on ch2.

## What's still manual

The scenario polls, so it ran unchanged everywhere. A real system test
waits on interrupts, runs on more than one engine at once, and checks the
data each transfer moved. Lab 14 puts the DMA in a system bench with two
engines and runs a scenario across both.
