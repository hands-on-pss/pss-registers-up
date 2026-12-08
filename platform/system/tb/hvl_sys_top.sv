// hvl_sys_top -- UVM side of the two-engine bench (pattern: platform/uvm/tb/hvl_top.sv).
`include "uvm_macros.svh"

module hvl_sys_top;
    import uvm_pkg::*;
    import fwvip_wb_xtor_pkg::*;
    import fwvip_wb_pkg::*;
    import wb_dma_env_pkg::*;
    import wb_dma_tests_pkg::*;
    import wb_dma_sys_env_pkg::*;
    import wb_dma_sys_tests_pkg::*;

    hdl_sys_top hdl_sys_top();

    initial begin
        fwvip_wb_initiator_config_p #(
            virtual wb_initiator_xtor_if #(32, 32), 32, 32)::set(
                null, "uvm_test_top.env.m_init*", "cfg", hdl_sys_top.u_host.u_if);

        uvm_config_db #(virtual wb_ram_dp #(32, 32))::set(null, "*", "ram0", hdl_sys_top.u_ram0);
        uvm_config_db #(virtual wb_ram_dp #(32, 32))::set(null, "*", "ram1", hdl_sys_top.u_ram1);

        uvm_config_db #(virtual wb_dma_sys_irq_if #(2))::set(null, "*", "sys_irq", hdl_sys_top.u_irq);

        run_test();
    end

    initial begin
        string tracefile;
        if ($value$plusargs("trace=%s", tracefile)) begin
            $dumpfile(tracefile);
            $dumpvars(0, hvl_sys_top);
        end else if ($test$plusargs("trace")) begin
            $dumpfile("waves.fst");
            $dumpvars(0, hvl_sys_top);
        end
    end

    initial begin
        #5ms;
        $fatal(1, "[hvl_sys_top] TIMEOUT");
    end
endmodule
