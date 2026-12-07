/* L1b host program: the generated driver (dma.h) on a tiny bus model of
 * the wb_dma channel registers. A csr write with CH_EN starts the channel;
 * the second csr read after that shows DONE. Prints each access like the
 * T1 double (dma_platform.py), so the two logs can be compared. */
#include <stdio.h>
#include <stdlib.h>
#include "dma.h"

#define BASE 0x10000000u
/* L1b-wrap's driver takes its base from the wrapper's exec init_up. */
#ifndef DMA_INIT
#define DMA_INIT(d, b) dma_init(d, b, BASE)
#endif
static uint32_t regs[0x100 / 4];
static int busy;

static void wr32(void *ctx, pssc_addr_t a, uint32_t d) {
    uint32_t off = a - BASE;
    (void)ctx;
    printf("BUS W 0x%08x 0x%08x\n", (unsigned)a, (unsigned)d);
    regs[off / 4] = d;
    if (off >= 0x20 && (off - 0x20) % 0x20 == 0 && (d & 1)) busy = 2;
}
static uint32_t rd32(void *ctx, pssc_addr_t a) {
    uint32_t off = a - BASE, v;
    (void)ctx;
    if (off >= 0x20 && (off - 0x20) % 0x20 == 0 && busy && --busy == 0)
        regs[off / 4] = (regs[off / 4] & ~1u) | 0x800;  /* DONE, !CH_EN */
    v = regs[off / 4];
    printf("BUS R 0x%08x 0x%08x\n", (unsigned)a, (unsigned)v);
    return v;
}
static void wr8(void *c, pssc_addr_t a, uint8_t d) { (void)c; (void)a; (void)d; abort(); }
static uint8_t rd8(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }
static void wr16(void *c, pssc_addr_t a, uint16_t d) { (void)c; (void)a; (void)d; abort(); }
static uint16_t rd16(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }
static void wr64(void *c, pssc_addr_t a, uint64_t d) { (void)c; (void)a; (void)d; abort(); }
static uint64_t rd64(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }

static const pssc_mem_if bus = {
    .write8 = wr8, .read8 = rd8, .write16 = wr16, .read16 = rd16,
    .write32 = wr32, .read32 = rd32, .write64 = wr64, .read64 = rd64,
    .ctx = NULL,
};

int main(void) {
    static dma_drv_c dev;
    uint32_t csr;
    DMA_INIT(&dev, &bus);
    csr = dma_copy(&dev, 1, 0x100, 0x4000, 4);
    printf("L1b done ch=1 csr=0x%08x\n", (unsigned)csr);
    csr = dma_copy(&dev, 2, 0x200, 0x4100, 8);
    printf("L1b done ch=2 csr=0x%08x\n", (unsigned)csr);
    return 0;
}
