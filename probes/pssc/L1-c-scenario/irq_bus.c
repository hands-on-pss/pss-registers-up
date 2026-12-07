/* irq bus model for c-host (W5): the wb_dma channel registers behind the
 * generated pssc_mem_write32/read32, as L1c's host_main.c. A csr write with
 * CH_EN starts the channel; two pssc_platform_poll() calls later it is DONE,
 * and with INE_DONE set and the channel routed by INT_MSK_A the model raises
 * interrupt line 0 (pssc_raise_irq), as a device's ISR would. Reading the
 * channel's csr clears its INT_SRC_A bit. */
#include <stdio.h>
#include "pssc_mem_fn.h"

void pssc_raise_irq(int irq);

#define BASE 0x10000000u
#define CSR(n) (0x20u + 0x20u * (n))
static uint32_t regs[0x100 / 4];
static uint32_t int_src;          /* INT_SRC_A: sources pending */
static int busy[4];

static int ch_of(uint32_t off) {
    return (off >= 0x20 && (off - 0x20) % 0x20 == 0) ? (int)((off - 0x20) / 0x20) : -1;
}
void pssc_mem_write32(pssc_addr_t a, uint32_t d) {
    uint32_t off = (uint32_t)(a - BASE); int ch = ch_of(off);
    printf("BUS W 0x%08x 0x%08x\n", (unsigned)a, (unsigned)d);
    regs[off / 4] = d;
    if (ch >= 0 && (d & 1)) busy[ch] = 2;
}
uint32_t pssc_mem_read32(pssc_addr_t a) {
    uint32_t off = (uint32_t)(a - BASE), v; int ch = ch_of(off);
    v = off == 0x0c ? int_src : regs[off / 4];      /* 0x0c: INT_SRC_A */
    if (ch >= 0) int_src &= ~(1u << ch);              /* csr read clears it */
    printf("BUS R 0x%08x 0x%08x\n", (unsigned)a, (unsigned)v);
    return v;
}

/* The platform's idle hook: advance the channels; raise the interrupt on a
 * routed completion. */
void pssc_platform_poll(void) {
    int ch;
    for (ch = 0; ch < 4; ch++) {
        if (busy[ch] && --busy[ch] == 0) {
            regs[CSR(ch) / 4] = (regs[CSR(ch) / 4] & ~1u) | 0x800;
            if ((regs[CSR(ch) / 4] & 0x40000) && (regs[0x04 / 4] & (1u << ch))) {
                int_src |= 1u << ch;
                printf("IRQ 0 src=0x%x\n", (unsigned)int_src);
                pssc_raise_irq(0);
            }
        }
    }
}
