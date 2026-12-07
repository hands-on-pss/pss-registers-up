/* L1c-sub host program (bug 31): the channel lives in a sub-component
 * (dev.c.done). dma_wait_ch() polls it, calling yield_(); the first
 * yield_() plays the interrupt and runs dma_isr(), which posts it. No
 * register traffic, so every bus access aborts. */
#include <stdio.h>
#include <stdlib.h>
#include "dma.h"

static dma_drv_c dev;
static int yields;

static void wr8(void *c, pssc_addr_t a, uint8_t d) { (void)c; (void)a; (void)d; abort(); }
static uint8_t rd8(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }
static void wr16(void *c, pssc_addr_t a, uint16_t d) { (void)c; (void)a; (void)d; abort(); }
static uint16_t rd16(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }
static void wr32(void *c, pssc_addr_t a, uint32_t d) { (void)c; (void)a; (void)d; abort(); }
static uint32_t rd32(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }
static void wr64(void *c, pssc_addr_t a, uint64_t d) { (void)c; (void)a; (void)d; abort(); }
static uint64_t rd64(void *c, pssc_addr_t a) { (void)c; (void)a; abort(); }
static const pssc_mem_if bus = {
    .write8 = wr8, .read8 = rd8, .write16 = wr16, .read16 = rd16,
    .write32 = wr32, .read32 = rd32, .write64 = wr64, .read64 = rd64,
    .ctx = NULL,
};

void yield_(void) {
    if (++yields == 1) { printf("ISR\n"); dma_isr(&dev); }
    if (yields > 10) { printf("L1c-sub stuck\n"); exit(1); }
}

int main(void) {
    dma_init(&dev, &bus);
    dma_wait_ch(&dev);
    printf("L1c-sub woken after %d yield(s)\n", yields);
    return 0;
}
