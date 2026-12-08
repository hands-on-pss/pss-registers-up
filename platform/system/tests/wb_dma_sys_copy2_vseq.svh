// ---- hand-written two-engine copy -------------------------------------------
//
// Both engines copy at once, each on its channel 0, between the shared RAMs in
// opposite directions and into different buffers:
//
//   engine 0: RAM0 0x0000 -> RAM1 0x4000
//   engine 1: RAM1 0x1000 -> RAM0 0x5000
//
// Each copy is the single-engine wb_dma_sw_copy_seq pointed at its engine's
// registers; completion is polled through that engine's INT_SRC_A, data is
// checked by backdoor. Repeated over a few sizes and chunk sizes.
class wb_dma_sys_copy2_vseq extends wb_dma_vseq;
    `uvm_object_utils(wb_dma_sys_copy2_vseq)

    function new(string name = "wb_dma_sys_copy2_vseq");
        super.new(name);
    endfunction

    task body();
        wb_dma_sys_env       senv;
        int                  sizes[]  = '{7, 33, 64};
        int                  chunks[] = '{0, 4};
        bit                  src_if[N_ENG]   = '{0, 1};
        bit                  dst_if[N_ENG]   = '{1, 0};
        logic [31:0]         src_base[N_ENG] = '{32'h0000, 32'h1000};
        logic [31:0]         dst_base[N_ENG] = '{32'h4000, 32'h5000};

        if (!$cast(senv, env))
            `uvm_fatal("SYSCOPY", "env is not a wb_dma_sys_env (run with wb_dma_sys_base_test)")

        foreach (sizes[si]) foreach (chunks[ci]) begin
            int n = sizes[si];
            env.sb.reset_counts();
            for (int e = 0; e < N_ENG; e++) begin
                env.mem.fill(src_if[e], src_base[e], n, 32'hE000 + e * 256 + si * 4 + ci);
                env.mem.clear(dst_if[e], dst_base[e], n);
            end

            for (int e = 0; e < N_ENG; e++) begin
                automatic int ee = e;
                fork begin
                    wb_dma_sw_copy_seq seq = wb_dma_sw_copy_seq::type_id::create(
                        $sformatf("copy_e%0d", ee));
                    seq.env      = env;
                    seq.m_regs   = senv.regs_of(ee);
                    seq.src_sel  = src_if[ee];
                    seq.dst_sel  = dst_if[ee];
                    seq.src_base = src_base[ee];
                    seq.dst_base = dst_base[ee];
                    seq.tot      = n;
                    seq.chunk    = chunks[ci];
                    seq.int_bank = 0;
                    seq.start(m_sequencer);
                end join_none
            end
            wait fork;

            for (int e = 0; e < N_ENG; e++)
                env.sb.check_copy(src_if[e], src_base[e], dst_if[e], dst_base[e], n);
            env.sb.check_done_count(N_ENG);
            `uvm_info("SYSCOPY", $sformatf("both engines copied %0d words (chunk %0d)",
                                           n, chunks[ci]), UVM_LOW)
        end
    endtask
endclass
