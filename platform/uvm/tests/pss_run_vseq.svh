// ---- run any exported PSS action, by name ---------------------------------
//
// The generic vseq for the labs: no lab adds SV. The PSS model arrives as a
// pssvm image (`.zbc`, built by `pssc build`) and runs in pssc's Python VM:
//
//   +pssvm.img=<file.zbc>                   the image (the flow supplies it)
//   +pssvm.run=<action>[:f=v,...][;...]     the exported actions to run, in
//                                           order, with any fields to pin
//   +pssvm.seed=<n>, +pssvm.verbosity=<n>   and pssvm's other options
//                                           (pssc docs/runtime-options.rst)
//   +wb_dma.pss_reg_base=<hex>              where the model's register block
//                                           is; 0, as the RAL map has it
//
// Interrupts: while the DUT's inta pin is high, the vseq calls the model's
// interrupt handler, the root's `notify_irq` (see serve_irq).
//
// The bench meets the model through pss_top_rt_pkg, which `pssc sv-api`
// generates from the platform's PSS alone (flow task `pss-plat-api`): the
// root, pss_top, and the imports the platform serves. pss_top_rt::create
// refuses an image whose imports differ from those; an image that only adds
// actions (every lab's does) loads, and its actions run by name.
//
// The model's register accesses arrive at `wb_dma_pss_imp`, which maps each
// one onto the RAL register at that offset and does a front-door access, so
// PSS register traffic is ordinary Wishbone traffic on the bus.
//
// Memory: below the register block, the model sees the two data RAMs side by
// side:
// if0's RAM at 0x0000..0x7fff and if1's at 0x8000..0xffff. 32-bit accesses
// there are backdoor peeks and pokes (env.mem), in zero time; the DMA
// reaches the same words over the bus at `addr & 'h7fff`.
//
// Messages: the bench prints PSS `message()` lines as `PSSVM-MSG: <text>`.

// The bench side of the model: its imports (none yet beyond memory) and the
// memory seam. pss_top_imp_base reports every one it is not given.
class wb_dma_pss_imp extends pss_top_imp_base #(uvm_object);
    // The data RAMs in the model's address space: if0's at 0, if1's above it.
    localparam addr_handle_t RAM_BYTES = 'h8000;

    wb_dma_regs       regs;
    wb_dma_mem_agent  mem;
    uvm_sequence_base parent;
    // Where the model's register block is, in the model's address space.
    addr_handle_t     reg_base;

    function new(wb_dma_regs regs, wb_dma_mem_agent mem,
                 uvm_sequence_base parent, addr_handle_t reg_base);
        super.new("wb_dma_pss_imp");
        this.regs     = regs;
        this.mem      = mem;
        this.parent   = parent;
        this.reg_base = reg_base;
    endfunction

    protected virtual function uvm_reg reg_at(addr_handle_t addr);
        uvm_reg r = null;
        if (addr >= reg_base)
            r = regs.default_map.get_reg_by_offset(addr - reg_base);
        return r;
    endfunction

    // A register, else a data RAM (sets ram_if), else an error.
    protected function bit decode(addr_handle_t addr, output uvm_reg r,
                                  output int ram_if);
        r = reg_at(addr);
        ram_if = -1;
        if (r != null) return 1;
        if (mem != null && addr < 2 * RAM_BYTES) begin
            ram_if = addr / RAM_BYTES;
            return 1;
        end
        `uvm_error("PSS_IMP", $sformatf(
            "PSS access at 'h%0h: no register or RAM there (register base 'h%0h, RAMs at 0..'h%0h)",
            addr, reg_base, 2 * RAM_BYTES - 1))
        return 0;
    endfunction

    virtual task write32(addr_handle_t addr, bit [31:0] data);
        uvm_status_e st;
        uvm_reg r;
        int     ram_if;
        if (!decode(addr, r, ram_if)) return;
        if (ram_if >= 0) begin
            mem.poke(ram_if, addr % RAM_BYTES, data);
            `uvm_info("PSS_IMP", $sformatf("MEM W 'h%08h 'h%08h", addr, data), UVM_HIGH)
            return;
        end
        // A start line as well as an end line, at UVM_HIGH: two branches'
        // accesses in flight at once show as overlapping pairs (probe E4).
        `uvm_info("PSS_IMP", $sformatf("W> %s 'h%08h", r.get_full_name(), data), UVM_HIGH)
        r.write(st, data, .parent(parent));
        `uvm_info("PSS_IMP", $sformatf("W %s 'h%08h", r.get_full_name(), data), UVM_HIGH)
    endtask

    virtual task read32(addr_handle_t addr, output bit [31:0] data);
        uvm_status_e   st;
        uvm_reg_data_t v;
        uvm_reg r;
        int     ram_if;
        data = 0;
        if (!decode(addr, r, ram_if)) return;
        if (ram_if >= 0) begin
            data = mem.peek(ram_if, addr % RAM_BYTES);
            `uvm_info("PSS_IMP", $sformatf("MEM R 'h%08h 'h%08h", addr, data), UVM_HIGH)
            return;
        end
        `uvm_info("PSS_IMP", $sformatf("R> %s", r.get_full_name()), UVM_HIGH)
        r.read(st, v, .parent(parent));
        data = v;
        `uvm_info("PSS_IMP", $sformatf("R %s 'h%08h", r.get_full_name(), data), UVM_HIGH)
    endtask
endclass

class pss_run_vseq extends wb_dma_vseq;
    `uvm_object_utils(pss_run_vseq)

    function new(string name = "pss_run_vseq");
        super.new(name);
    endfunction

    // Deliver inta to the model: while the pin is high, call the root's
    // notify_irq and wait for it to return, then give a cleared source two
    // clocks to drop the pin (a flop behind INT_SRC_A) and look again. Level,
    // not edge: a channel that finishes while the pin is already high makes
    // no edge, so an edge-driven bench would lose its interrupt. The handler
    // runs as a call of its own, beside the traversal blocked in its exec
    // (pssvm runs one traversal and any number of function calls). The
    // handler gets the line, 0 for inta, if it takes a parameter
    // (notify_irq(int irq)); call_irq calls one with none without it.
    protected task serve_irq(pssvm_vm v, virtual wb_dma_irq_if irq);
        longint unsigned ret;
        forever begin
            wait (irq.inta === 1'b1);
            `uvm_info("PSS_IRQ", "inta high: calling notify_irq", UVM_LOW)
            v.call_irq("notify_irq", 0, ret);
            if (v.status() != 1) begin
                `uvm_error("PSS_IRQ", $sformatf(
                    "inta is high, and the model's handler failed (has the image's pss_top a notify_irq?): %s",
                    v.error()))
                return;
            end
            repeat (2) @(posedge irq.clk);
        end
    endtask

    // The bench side of the model; a bench with more register blocks
    // overrides this (platform/system: pss_sys_run_vseq).
    protected virtual function wb_dma_pss_imp make_imp(addr_handle_t reg_base);
        wb_dma_pss_imp imp = new(regs(), env.mem, this, reg_base);
        return imp;
    endfunction

    // Fork the interrupt servers (join_none); `disable fork` at the end of
    // body stops them. No "irq" interface (another bench): no interrupts.
    protected virtual task start_irq(pssvm_vm v);
        virtual wb_dma_irq_if irq;
        if (uvm_config_db #(virtual wb_dma_irq_if)::get(null, "", "irq", irq))
            fork
                serve_irq(v, irq);
            join_none
    endtask

    task body();
        addr_handle_t     reg_base = 0;
        pssvm_run_t       runs[$];
        pssvm_if          vm;
        pss_top_exp_if    top;
        wb_dma_pss_imp    imp;
        pssvm_vm          v;

        void'($value$plusargs("wb_dma.pss_reg_base=%h", reg_base));

        vm = pssvm::load();     // +pssvm.img
        if (vm == null) begin
            `uvm_fatal("PSS_RUN", "cannot load the PSS image (+pssvm.img=<image.zbc>); the reason is above")
            return;
        end
        imp = make_imp(reg_base);
        top = pss_top_rt::create(vm, imp);
        if (top == null) begin
            `uvm_fatal("PSS_RUN", "the image does not fit this bench's pss_top (see the PSSVM-ERROR above)")
            return;     // $finish lets this thread run on to its next wait
        end

        if ($cast(v, vm))
            start_irq(v);

        vm.runs(runs);          // +pssvm.run
        if (runs.size() == 0) begin
            `uvm_fatal("PSS_RUN", "no +pssvm.run=<action>[:field=value,...]")
            return;
        end
        foreach (runs[i]) begin
            `uvm_info("PSS_RUN", $sformatf("running %s", runs[i].action), UVM_LOW)
            vm.traverse(runs[i].action, runs[i].ov);
            if (vm.status() != 1)
                `uvm_error("PSS_RUN", $sformatf("%s failed: %s",
                                                runs[i].action, vm.error()))
        end
        disable fork;           // serve_irq
    endtask
endclass
