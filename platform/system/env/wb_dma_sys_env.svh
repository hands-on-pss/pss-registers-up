// ---- two-engine env --------------------------------------------------------
//
// wb_dma_env builds `ral` (now engine 0) and the mem agent; this adds `ral1`
// for engine 1 and moves each register map to its engine's base. Both maps
// drive the one initiator sequencer. The mem agent becomes wb_dma_sys_mem
// through a factory override (set in wb_dma_sys_base_test), so the base
// class's build_phase creates the right one.
class wb_dma_sys_env extends wb_dma_env;
    `uvm_component_utils(wb_dma_sys_env)

    wb_dma_ral_cfg  ral1;

    function new(string name, uvm_component parent);
        super.new(name, parent);
    endfunction

    function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        ral.regs.default_map.set_base_addr(SYS_REG_BASE[0]);
        ral1 = wb_dma_ral_cfg::type_id::create("ral1");
        ral1.build_model("regs1");
        ral1.regs.default_map.set_base_addr(SYS_REG_BASE[1]);
    endfunction

    function void connect_phase(uvm_phase phase);
        super.connect_phase(phase);
        ral1.set_sequencer(m_init.m_seqr);
    endfunction

    // The register block of engine e.
    function wb_dma_regs regs_of(int e);
        return (e == 0) ? ral.regs : ral1.regs;
    endfunction
endclass
