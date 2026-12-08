// ---- run a PSS action on the two-engine bench -------------------------------
//
// pss_run_vseq (platform/uvm/tests) with the two things this bench has more
// of. Registers: engine e's block is at SYS_REG_BASE[e] (0x10000, 0x20000) in
// the model's address space, where its RAL map is too, so a model address is
// a bus address; run with +wb_dma.pss_reg_base=0. Interrupts: one server per
// engine, each calling the root's notify_irq(int irq) with its engine's inta
// line, 2*e (wb_dma_sys_irq_if).

// Decodes both engines' register blocks; RAMs as the single-engine bench.
class wb_dma_sys_pss_imp extends wb_dma_pss_imp;
    wb_dma_regs regs1;

    function new(wb_dma_regs regs, wb_dma_regs regs1, wb_dma_mem_agent mem,
                 uvm_sequence_base parent);
        super.new(regs, mem, parent, 0);
        this.regs1 = regs1;
    endfunction

    protected virtual function uvm_reg reg_at(addr_handle_t addr);
        uvm_reg r = super.reg_at(addr);
        if (r == null)
            r = regs1.default_map.get_reg_by_offset(addr);
        return r;
    endfunction
endclass

class pss_sys_run_vseq extends pss_run_vseq;
    `uvm_object_utils(pss_sys_run_vseq)

    function new(string name = "pss_sys_run_vseq");
        super.new(name);
    endfunction

    protected virtual function wb_dma_pss_imp make_imp(addr_handle_t reg_base);
        wb_dma_sys_env     senv;
        wb_dma_sys_pss_imp imp;
        if (!$cast(senv, env))
            `uvm_fatal("PSS_RUN", "env is not a wb_dma_sys_env (run with wb_dma_sys_base_test)")
        imp = new(senv.regs_of(0), senv.regs_of(1), env.mem, this);
        return imp;
    endfunction

    // As pss_run_vseq::serve_irq, for engine e's inta, line 2*e.
    protected task serve_line(pssvm_vm v, virtual wb_dma_sys_irq_if #(N_ENG) irq, int e);
        longint unsigned ret;
        forever begin
            wait (irq.inta[e] === 1'b1);
            `uvm_info("PSS_IRQ", $sformatf("engine %0d inta high: calling notify_irq(%0d)", e, 2 * e), UVM_LOW)
            v.call_irq("notify_irq", 2 * e, ret);
            if (v.status() != 1) begin
                `uvm_error("PSS_IRQ", $sformatf(
                    "engine %0d's inta is high, and the model's handler failed: %s", e, v.error()))
                return;
            end
            repeat (2) @(posedge irq.clk);
        end
    endtask

    protected virtual task start_irq(pssvm_vm v);
        virtual wb_dma_sys_irq_if #(N_ENG) irq;
        if (!uvm_config_db #(virtual wb_dma_sys_irq_if #(N_ENG))::get(null, "", "sys_irq", irq)) begin
            `uvm_error("PSS_IRQ", "no \"sys_irq\" interface (hvl_sys_top publishes it)")
            return;
        end
        for (int e = 0; e < N_ENG; e++)
            fork
                automatic int ee = e;
                serve_line(v, irq, ee);
            join_none
    endtask
endclass
