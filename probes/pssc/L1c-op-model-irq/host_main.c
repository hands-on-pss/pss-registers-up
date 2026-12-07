/* L1c host program: interrupt-driven completion in the generated driver.
 * The bus model finishes a channel two yield_() calls after it starts; with
 * INE_DONE set and the channel routed by INT_MSK_A, the "interrupt" is
 * yield_() calling the driver's ISR, dma_notify_irq(), which posts the
 * channel dma_copy_irq() waits on. */
#include <stdio.h>
#include <stdlib.h>
#include "dma.h"

#define BASE 0x10000000u
#define CSR(n) (0x20u + 0x20u * (n))
static uint32_t regs[0x100 / 4];
static uint32_t int_src;          /* INT_SRC_A: sources pending */
static int busy[4];
static dma_drv_c dev;

static int ch_of(uint32_t off) {
    return (off >= 0x20 && (off - 0x20) % 0x20 == 0) ? (int)((off - 0x20) / 0x20) : -1;
}
static void wr32(void *ctx, pssc_addr_t a, uint32_t d) {
    uint32_t off = a - BASE; int ch = ch_of(off);
    (void)ctx;
    printf("BUS W 0x%08x 0x%08x\n", (unsigned)a, (unsigned)d);
    regs[off / 4] = d;
    if (ch >= 0 && (d & 1)) busy[ch] = 2;
}
static uint32_t rd32(void *ctx, pssc_addr_t a) {
    uint32_t off = a - BASE, v; int ch = ch_of(off);
    (void)ctx;
    v = off == 0x0c ? int_src : regs[off / 4];      /* 0x0c: INT_SRC_A */
    if (ch >= 0) int_src &= ~(1u << ch);              /* csr read clears it */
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

/* The platform's wait hook: advance the model; on a completion routed to
 * inta, run the ISR, as an interrupt would. */
void yield_(void) {
    int ch;
    for (ch = 0; ch < 4; ch++) {
        if (busy[ch] && --busy[ch] == 0) {
            regs[CSR(ch) / 4] = (regs[CSR(ch) / 4] & ~1u) | 0x800;
            if ((regs[CSR(ch) / 4] & 0x40000) && (regs[0x04 / 4] & (1u << ch)))
                int_src |= 1u << ch;
        }
    }
    if (int_src) { printf("IRQ src=0x%x\n", (unsigned)int_src); dma_notify_irq(&dev); }
}

int main(void) {
    dma_init(&dev, &bus, BASE);
    dma_copy_irq(&dev, 1, 0x100, 0x4000, 4);
    printf("L1c woken ch=1\n");
    dma_copy_irq(&dev, 2, 0x200, 0x4100, 8);
    printf("L1c woken ch=2\n");
    return 0;
}
