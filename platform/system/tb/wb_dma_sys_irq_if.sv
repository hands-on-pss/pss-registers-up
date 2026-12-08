// The engines' interrupt pins, for the class side: published by hvl_sys_top
// as "sys_irq". Engine e's inta is interrupt line 2*e, its intb line 2*e+1
// (the numbering of the T1 double of pssc's M2b-irq-line probe); the PSS
// model's notify_irq(int irq) gets that number. Levels, as wb_dma_irq_if.
interface wb_dma_sys_irq_if #(parameter int N = 2)
        (input logic clk, input logic [N-1:0] inta, input logic [N-1:0] intb);
endinterface
