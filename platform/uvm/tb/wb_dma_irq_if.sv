// The DUT's interrupt pins, for the class side: published by hvl_top as
// "irq" and watched by pss_run_vseq, which calls the PSS model's interrupt
// handler while inta is high. inta/intb are levels (wb_dma_rf.v): high while
// INT_SRC_A/B is nonzero, one clock behind it.
interface wb_dma_irq_if (input logic clk, input logic inta, input logic intb);
endinterface
