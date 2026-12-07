/* L1b-wrap host program: L1b's, with the driver's base coming from the
 * peakrdl wrapper's exec init_up (0x10000000) rather than from _init. */
#define DMA_INIT(d, b) dma_init(d, b)
#include "../L1b-op-model-c/host_main.c"
