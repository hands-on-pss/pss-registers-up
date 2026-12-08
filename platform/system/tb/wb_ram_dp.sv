// ----------------------------------------------------------------------------
// Combinational, 0-wait-state WISHBONE RAM with two target ports on one
// memory: the shared RAM of the two-engine system bench. Each engine's master
// port on the same interface (if0 or if1) gets a port here, so a word one
// engine writes is the word the other reads.
//
// Both ports ACK the same cycle CYC & STB are asserted, as wb_ram_slv does
// (platform/uvm/tb): the wb_dma engine is proven only against a 0-wait-state
// memory, so the RAM is dual-ported rather than arbitrated. Two writes to the
// same word in one cycle: port b wins (the scenarios never do it).
//
// poke/peek/inject_err as wb_ram_slv, for the class side (wb_dma_sys_mem).
// An injected error or an out-of-range access hits on either port.
// ----------------------------------------------------------------------------
interface wb_ram_dp #(
        parameter int AW    = 32,
        parameter int DW    = 32,
        parameter int WORDS = 8192      // 32 KiB, as wb_ram_slv
    ) (
        input  wire            clock,
        input  wire [AW-1:0]   a_adr,
        input  wire [DW-1:0]   a_dat_w,
        output wire [DW-1:0]   a_dat_r,
        input  wire [DW/8-1:0] a_sel,
        input  wire            a_cyc,
        input  wire            a_stb,
        input  wire            a_we,
        output wire            a_ack,
        output wire            a_err,
        input  wire [AW-1:0]   b_adr,
        input  wire [DW-1:0]   b_dat_w,
        output wire [DW-1:0]   b_dat_r,
        input  wire [DW/8-1:0] b_sel,
        input  wire            b_cyc,
        input  wire            b_stb,
        input  wire            b_we,
        output wire            b_ack,
        output wire            b_err
    );
    localparam int IDXW = $clog2(WORDS);

    logic [DW-1:0]   mem [0:WORDS-1];
    wire  [IDXW-1:0] a_idx = a_adr[IDXW+1:2];
    wire  [IDXW-1:0] b_idx = b_adr[IDXW+1:2];

    bit            err_en = 1'b0;
    logic [AW-1:0] err_addr;
    wire a_hit = (err_en & (a_adr == err_addr)) | (|a_adr[AW-1:IDXW+2]);
    wire b_hit = (err_en & (b_adr == err_addr)) | (|b_adr[AW-1:IDXW+2]);

    assign a_ack   = a_cyc & a_stb & ~a_hit;
    assign a_err   = a_cyc & a_stb &  a_hit;
    assign a_dat_r = mem[a_idx];
    assign b_ack   = b_cyc & b_stb & ~b_hit;
    assign b_err   = b_cyc & b_stb &  b_hit;
    assign b_dat_r = mem[b_idx];

    always @(posedge clock) begin
        if (a_cyc & a_stb & a_we & ~a_hit)
            for (int b = 0; b < DW/8; b++)
                if (a_sel[b]) mem[a_idx][b*8 +: 8] <= a_dat_w[b*8 +: 8];
        if (b_cyc & b_stb & b_we & ~b_hit)
            for (int b = 0; b < DW/8; b++)
                if (b_sel[b]) mem[b_idx][b*8 +: 8] <= b_dat_w[b*8 +: 8];
    end

    function automatic void inject_err(logic [AW-1:0] a); err_en = 1'b1; err_addr = a; endfunction

    function automatic void poke(logic [AW-1:0] a, logic [DW-1:0] d);
        mem[a[IDXW+1:2]] = d;
    endfunction
    function automatic logic [DW-1:0] peek(logic [AW-1:0] a);
        return mem[a[IDXW+1:2]];
    endfunction
endinterface
