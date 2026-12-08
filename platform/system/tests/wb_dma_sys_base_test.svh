// ---- base test for the two-engine bench ------------------------------------
class wb_dma_sys_base_test extends wb_dma_base_test;
    `uvm_component_utils(wb_dma_sys_base_test)

    function new(string name, uvm_component parent);
        super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
        wb_dma_env::type_id::set_type_override(wb_dma_sys_env::get_type());
        wb_dma_mem_agent::type_id::set_type_override(wb_dma_sys_mem::get_type());
        super.build_phase(phase);
    endfunction
endclass
