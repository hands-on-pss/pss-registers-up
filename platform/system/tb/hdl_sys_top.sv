// HDL top for the two-engine system bench (lab 14). Two OpenCores wb_dma_top
// engines, configured as the one in platform/uvm/tb/hdl_top.sv (see its notes
// on the RTL's swapped data-port names, chN_conf, pri_sel and the Verilator
// flags), on:
//
//   * one host register bus (one fwvip-wb initiator), decoded by address:
//     engine e's registers at 0x1_0000 * (e+1) -- 0x10000 and 0x20000, above
//     the RAMs. Both engines keep rf_addr = 0 (the RTL selects its register
//     file on adr[31:28] == rf_addr), so each sees the full address and uses
//     the low bits. An address that decodes to no engine ends in ERR.
//   * two shared data RAMs: u_ram0 serves both engines' if0 master ports,
//     u_ram1 both engines' if1 ports (wb_ram_dp, 0 wait states on both ports).
//     The memory map is the single-engine bench's: if0's RAM at 0..0x7fff,
//     if1's at 0x8000..0xffff, each reached by the DMA at addr & 'h7fff.
//   * one interrupt line per engine pin (u_irq): inta of engine e is line 2*e.
module hdl_sys_top;
    localparam int N = 2;

    logic clk = 1'b0;
    logic rst = 1'b1;
    always #5ns clk = ~clk;

    initial begin
        rst = 1'b1;
        repeat (5) @(posedge clk);
        rst = 1'b0;
    end

    // ---- host bus, and its decode onto the engines --------------------------
    wire [31:0] h_dat_w, h_dat_r, h_adr;  wire [3:0] h_sel;
    wire        h_we, h_cyc, h_stb, h_ack, h_err;

    wire [31:0] s_dat_r [N];
    wire [N-1:0] s_ack, s_err, hsel;
    wire        h_none = h_cyc & h_stb & ~|hsel;

    // ---- per-engine master buses (index: engine) ----------------------------
    wire [31:0] m0_adr [N], m0_dat_w [N], m0_dat_r [N];  wire [3:0] m0_sel [N];
    wire [N-1:0] m0_we, m0_cyc, m0_stb, m0_ack, m0_err;
    wire [31:0] m1_adr [N], m1_dat_w [N], m1_dat_r [N];  wire [3:0] m1_sel [N];
    wire [N-1:0] m1_we, m1_cyc, m1_stb, m1_ack, m1_err;
    wire [N-1:0] inta, intb;

    for (genvar e = 0; e < N; e++) begin : g_dma
        assign hsel[e] = (h_adr[31:16] == 16'(e + 1));
        wire [3:0] dma_ack;

        wb_dma_top #(.ch_count(4), .pri_sel(2'h2),
                     .ch0_conf(4'h5), .ch1_conf(4'h5), .ch2_conf(4'h5), .ch3_conf(4'h5)) dut (
            .clk_i(clk), .rst_i(rst),
            // IF0 slave / CPU register port: this engine's slice of the host bus
            .wb0m_data_i(h_dat_w), .wb0m_data_o(s_dat_r[e]), .wb0_addr_i(h_adr),
            .wb0_sel_i(h_sel), .wb0_we_i(h_we), .wb0_cyc_i(h_cyc & hsel[e]),
            .wb0_stb_i(h_stb & hsel[e]),
            .wb0_ack_o(s_ack[e]), .wb0_err_o(s_err[e]), .wb0_rty_o(),
            // IF0 master / memory port to u_ram0
            .wb0s_data_i(m0_dat_r[e]), .wb0s_data_o(m0_dat_w[e]), .wb0_addr_o(m0_adr[e]),
            .wb0_sel_o(m0_sel[e]), .wb0_we_o(m0_we[e]), .wb0_cyc_o(m0_cyc[e]), .wb0_stb_o(m0_stb[e]),
            .wb0_ack_i(m0_ack[e]), .wb0_err_i(m0_err[e]), .wb0_rty_i(1'b0),
            // IF1 slave tied off
            .wb1m_data_i(32'h0), .wb1m_data_o(), .wb1_addr_i(32'h0),
            .wb1_sel_i(4'h0), .wb1_we_i(1'b0), .wb1_cyc_i(1'b0), .wb1_stb_i(1'b0),
            .wb1_ack_o(), .wb1_err_o(), .wb1_rty_o(),
            // IF1 master / memory port to u_ram1
            .wb1s_data_i(m1_dat_r[e]), .wb1s_data_o(m1_dat_w[e]), .wb1_addr_o(m1_adr[e]),
            .wb1_sel_o(m1_sel[e]), .wb1_we_o(m1_we[e]), .wb1_cyc_o(m1_cyc[e]), .wb1_stb_o(m1_stb[e]),
            .wb1_ack_i(m1_ack[e]), .wb1_err_i(m1_err[e]), .wb1_rty_i(1'b0),
            .dma_req_i(4'h0), .dma_ack_o(dma_ack), .dma_nd_i(4'h0), .dma_rest_i(4'h0),
            .inta_o(inta[e]), .intb_o(intb[e]));
    end

    assign h_dat_r = hsel[1] ? s_dat_r[1] : s_dat_r[0];
    assign h_ack   = |s_ack;
    assign h_err   = (|s_err) | h_none;

    wb_initiator_xtor u_host (
        .clock(clk), .reset(rst),
        .adr(h_adr), .dat_w(h_dat_w), .dat_r(h_dat_r),
        .cyc(h_cyc), .stb(h_stb), .sel(h_sel), .we(h_we), .ack(h_ack), .err(h_err));

    // ---- shared data RAMs: port a = engine 0, port b = engine 1 -------------
    wb_ram_dp #(.AW(32), .DW(32)) u_ram0 (
        .clock(clk),
        .a_adr(m0_adr[0]), .a_dat_w(m0_dat_w[0]), .a_dat_r(m0_dat_r[0]), .a_sel(m0_sel[0]),
        .a_cyc(m0_cyc[0]), .a_stb(m0_stb[0]), .a_we(m0_we[0]), .a_ack(m0_ack[0]), .a_err(m0_err[0]),
        .b_adr(m0_adr[1]), .b_dat_w(m0_dat_w[1]), .b_dat_r(m0_dat_r[1]), .b_sel(m0_sel[1]),
        .b_cyc(m0_cyc[1]), .b_stb(m0_stb[1]), .b_we(m0_we[1]), .b_ack(m0_ack[1]), .b_err(m0_err[1]));
    wb_ram_dp #(.AW(32), .DW(32)) u_ram1 (
        .clock(clk),
        .a_adr(m1_adr[0]), .a_dat_w(m1_dat_w[0]), .a_dat_r(m1_dat_r[0]), .a_sel(m1_sel[0]),
        .a_cyc(m1_cyc[0]), .a_stb(m1_stb[0]), .a_we(m1_we[0]), .a_ack(m1_ack[0]), .a_err(m1_err[0]),
        .b_adr(m1_adr[1]), .b_dat_w(m1_dat_w[1]), .b_dat_r(m1_dat_r[1]), .b_sel(m1_sel[1]),
        .b_cyc(m1_cyc[1]), .b_stb(m1_stb[1]), .b_we(m1_we[1]), .b_ack(m1_ack[1]), .b_err(m1_err[1]));

    wb_dma_sys_irq_if #(.N(N)) u_irq (.clk(clk), .inta(inta), .intb(intb));
endmodule
