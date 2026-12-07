// A2 standalone, Python VM (pyvm over pyhdl-if): the full pssvm_if API.
// Load the image (+pssvm.img), make pss_top the root (+pssvm.root to change),
// and traverse each action of +pssvm.run=<action>[:f=v,...][;<action>...].
module top;
  import zsp_rt_bc_pkg::*;
  import pssvm_pkg::*;

  class print_plat extends zsp_rt_bc_platform_if;
    virtual task write32(longint unsigned addr, bit [31:0] data);
      $display("BUS W 0x%08h 0x%08h", addr, data);
    endtask
    virtual task read32(longint unsigned addr, output bit [31:0] data);
      data = 0;
      $display("BUS R 0x%08h 0x%08h", addr, data);
    endtask
    virtual function void message(int sev, string text);
      $display("PSS: %s", text);
    endfunction
  endclass

  initial begin
    string root = "pss_top";
    pssvm_run_t runs[$];
    pssvm_if vm;
    pssvm_vm v;
    print_plat plat = new();
    vm = pssvm::load();
    if (vm == null) $fatal(1, "pssvm::load failed");
    begin string r; if (vm.option("root", r)) root = r; end  // output arg: always written
    if (!$cast(v, vm)) $fatal(1, "not a pssvm_vm");
    if (!v.make_root(root, plat)) $fatal(1, "make_root: %s", vm.error());
    vm.runs(runs);
    if (runs.size() == 0) $fatal(1, "no +pssvm.run");
    foreach (runs[i]) begin
      vm.traverse(runs[i].action, runs[i].ov);
      if (vm.status() != 1) $fatal(1, "traverse %s: %s", runs[i].action, vm.error());
      $display("A2 PASS %s", runs[i].action);
    end
    $finish;
  end
endmodule
