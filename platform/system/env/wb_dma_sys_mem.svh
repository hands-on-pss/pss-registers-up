// ---- data-memory backdoor over the shared dual-port RAMs -----------------
//
// Same API as wb_dma_mem_agent (if_sel 0 = u_ram0, 1 = u_ram1); both engines
// see the same two RAMs, so a buffer address means the same word to either.
class wb_dma_sys_mem extends wb_dma_mem_agent;
    `uvm_object_utils(wb_dma_sys_mem)

    virtual wb_ram_dp #(32, 32) dp[2];

    function new(string name = "wb_dma_sys_mem");
        super.new(name);
    endfunction

    // Seat the two RAM interfaces published by hvl_sys_top.
    virtual function void connect_vifs(uvm_component ctxt);
        if (!uvm_config_db #(virtual wb_ram_dp #(32, 32))::get(ctxt, "", "ram0", dp[0]))
            `uvm_fatal("MEM", "no ram0 (wb_ram_dp) vif in config_db")
        if (!uvm_config_db #(virtual wb_ram_dp #(32, 32))::get(ctxt, "", "ram1", dp[1]))
            `uvm_fatal("MEM", "no ram1 (wb_ram_dp) vif in config_db")
    endfunction

    virtual function void poke(bit if_sel, logic [31:0] adr, logic [31:0] dat);
        dp[if_sel].poke(adr, dat);
    endfunction

    virtual function logic [31:0] peek(bit if_sel, logic [31:0] adr);
        return dp[if_sel].peek(adr);
    endfunction

    virtual function void inject_err(bit if_sel, logic [31:0] adr);
        dp[if_sel].inject_err(adr);
    endfunction
endclass
