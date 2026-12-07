/* L2: a stand-in for the lab's driver call; prints what it was given. */
#include <stdio.h>
#include "dma_copy.h"
struct dma_dev dev;
void dma_copy(struct dma_dev *d, unsigned ch, unsigned src, unsigned dst,
              unsigned words) {
    printf("dma_copy ch=%u src=0x%x dst=0x%x words=%u\n", ch, src, dst, words);
    (void)d;
}
