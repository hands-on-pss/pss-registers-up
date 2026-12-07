/* L2: what the template text names (the lab's driver header). Passed to
 * every C file with -include until pssc emits `exec header C`. */
#ifndef DMA_COPY_H
#define DMA_COPY_H
struct dma_dev { int id; };
extern struct dma_dev dev;
void dma_copy(struct dma_dev *d, unsigned ch, unsigned src, unsigned dst,
              unsigned words);
#endif
