/* The wb_dma host model for lab.CRun (platform/flow.yaml): the channel
 * registers behind the generated code's pssc_mem_write32/read32 (they replace
 * pssc_bodies.c's weak flat store). Register block at 0x10000000, as on the
 * UVM bench. A CSR write with CH_EN starts the channel; the second CSR read
 * after it shows DONE. Every access is printed (BUS W/R addr data). */
#include <stdio.h>
#include "pssc_mem_fn.h"

#define BASE 0x10000000u
static uint32_t regs[0x100 / 4];
static int busy;

void pssc_mem_write32(pssc_addr_t a, uint32_t d) {
    uint32_t off = (uint32_t)(a - BASE);
    printf("BUS W 0x%08x 0x%08x\n", (unsigned)a, (unsigned)d);
    regs[off / 4] = d;
    if (off >= 0x20 && (off - 0x20) % 0x20 == 0 && (d & 1)) busy = 2;
}
uint32_t pssc_mem_read32(pssc_addr_t a) {
    uint32_t off = (uint32_t)(a - BASE), v;
    if (off >= 0x20 && (off - 0x20) % 0x20 == 0 && busy && --busy == 0)
        regs[off / 4] = (regs[off / 4] & ~1u) | 0x800;  /* DONE, !CH_EN */
    v = regs[off / 4];
    printf("BUS R 0x%08x 0x%08x\n", (unsigned)a, (unsigned)v);
    return v;
}
