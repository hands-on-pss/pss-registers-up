// ======================================================================
// wb_dma_sys_env_pkg -- the UVM environment for the two-engine bench
// (tb/hdl_sys_top.sv): two wb_dma engines sharing the data RAMs, one host
// bus decoded by address.
//
// Built on the single-engine env (platform/uvm/env), not beside it:
//
//   wb_dma_sys_mem  -- the same backdoor API over the dual-port RAMs.
//   wb_dma_sys_env  -- wb_dma_env with a second register model: engine e's
//                      registers sit at SYS_REG_BASE[e] on the one initiator.
//
// The single-engine sequences run unchanged on either engine: point
// wb_dma_base_seq.m_regs at env.regs_of(e).
// ======================================================================
`include "uvm_macros.svh"

package wb_dma_sys_env_pkg;
    import uvm_pkg::*;
    import fwvip_wb_pkg::*;
    import wb_dma_env_pkg::*;

    localparam int N_ENG = 2;

    // Register base of engine e: hdl_sys_top selects engine e when
    // h_adr[31:16] == e+1.
    localparam logic [31:0] SYS_REG_BASE[N_ENG] = '{32'h0001_0000, 32'h0002_0000};

    `include "wb_dma_sys_mem.svh"
    `include "wb_dma_sys_env.svh"
endpackage
