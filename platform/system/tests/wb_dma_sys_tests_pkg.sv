// ======================================================================
// wb_dma_sys_tests_pkg -- tests for the two-engine bench. The test is
// wb_dma_base_test with the env and mem agent swapped by factory override,
// so +SEQ=<vseq> selects the scenario exactly as on the single-engine bench.
// ======================================================================
`include "uvm_macros.svh"

package wb_dma_sys_tests_pkg;
    import uvm_pkg::*;
    import fwvip_wb_pkg::*;
    import wb_dma_env_pkg::*;
    import wb_dma_tests_pkg::*;
    import wb_dma_sys_env_pkg::*;
    import pssvm_pkg::*;
    import pssc_reg_pkg::addr_handle_t;

    `include "wb_dma_sys_copy2_vseq.svh"
    `include "pss_sys_run_vseq.svh"
    `include "wb_dma_sys_base_test.svh"
endpackage
