# A2. pssvm in the bench: first pass

Not a scripted probe yet (no probe.conf; `run.sh` skips it). This records a
run of pssc-debug's own wb_dma bench in vm mode, as the evidence for
choosing the pssvm path. The step after is the same thing in *our* bench.

## What was run

On a copy of `pssc-debug/examples/fw_wb_dma_uvm` (pssc-debug `f1510c3`,
nothing in the tree edited):

```sh
export PSSC_ROOT=/packets/psstools/pssc-debug; . ./env.sh
dfm run uvm.tests-vm -D images=tlm --tests sw_copy      # 1/1 pass

PYHDL_IF_PYTHON=$PSSC_ROOT/packages/python/bin/python \
PYTHONPATH=$PSSC_ROOT/src:$PSSC_ROOT/src/pssc/share/py PSSC_NO_DAEMON=1 \
rundir/fw-wb-dma.uvm.sim-img.tlm.opt/dv.uvm.tb-img.sim-img/obj_dir/simv \
  +UVM_TESTNAME=wb_dma_sw_copy_test +pss_impl=vm \
  +pss_img=rundir/fw-wb-dma.pss.op-model-vm-img/wb_dma_c.zbc
```

- Build 56 s wall (49 s of it the Verilator build of the UVM image; pssc
  about 1 s). Run 1.1 s; `wb_dma_par_xfer_test` 0.9 s. Both pass.
- Verilator 5.052 pinned (`env.sh:11`: 5.055 fails on the generated
  class model).

## What the bench has to carry

- Python VM: `pyhdl_if.sv` (`HAVE_PYHDL_IF`), be-bc's py variant of
  `zsp_rt_bc_pkg.sv`, `pssvm_pkg.sv`, `pssvm_uvm_pkg.sv`; link
  `libpyhdl_if.so`; at run time `PYHDL_IF_PYTHON` and
  `PYTHONPATH=$(pssc sv-pssvm-path --py)` (`src/pss/pssvm_gen.py:82-120`).
- Or the native C engine (zuspec-rt-eng over DPI-C): the `c` variant of
  `zsp_rt_bc_pkg.sv` plus `pssc sv-pssvm-path --lib`. No Python in the
  sim; the bench SV is the same.
- Bus and imports: the bench implements `zsp_rt_bc_platform_if`
  (`read8..64`/`write8..64`, `access`, `call_import`). In the example a
  generated `wb_dma_c_vm_plat` forwards to an import object
  (`tests/uvm/tests/wb_dma_par_xfer_seq.svh:18-94`).

## Selecting the action

- The API has it: `find_action(name)` (exported actions, exact name or
  unique suffix), `traverse(name, overrides)`, and
  `pssvm::parse_run("xfer_a:sz=64,mode=X", name, ov)`
  (`share/sv/pssvm_pkg.sv:580-626, 781-799, 831-873`).
- The example doesn't use it: fixed plusargs map to names, then a `case`
  calls typed tasks (`wb_dma_par_xfer_seq.svh:132-162`). No generic
  "run the action `+pss_run` names" sequence exists; one is sketched in
  `docs/design/pssvm-in-practice.md:755-765`.
- `traverse` needs a root: a generated `<T>_rt::create`, or
  `pssvm_vm::make_root(type, plat, "")` (`pssvm_pkg.sv:646`) with a
  hand-written platform. The second keeps labs free of generated SV, but
  the API is documented as "for generated packages".

## Second pass: our toolchain, standalone (Python VM)

`standalone/top_vm.sv` (no UVM): `pssvm::load`, `make_root("pss_top", plat)`,
`traverse` of `+pss_run=<action>[:f=v,...]`. Built with our Verilator 5.055
(the 5.052 pin is only for pssc-debug's generated class model):

```sh
verilator --cc --exe --main --timing -Wno-fatal +define+HAVE_PYHDL_IF \
  +incdir+<hdl_if share/dpi> +incdir+$(pssc sv-pssvm-path --rt-bc-incdir) \
  <hdl_if share/dpi>/pyhdl_if.sv $(pssc sv-pssvm-path --rt-bc py) \
  $(pssc sv-pssvm-path --file) top_vm.sv --top-module top -o simv
make -C obj_dir -f Vtop.mk VM_USER_LDFLAGS=Vtop__Dpi.o \
  VM_USER_LDLIBS="-L<hdl_if dir> -Wl,-rpath,<hdl_if dir> -lpyhdl_if -Wl,--export-dynamic"
```

`Vtop__Dpi.o` must be linked directly (the pyhdl-if library refers to the SV
DPI exports); our hdlsim already does this for `dpilibs`.

Results (build 11 s, each run about 0.5 s):
- Lab 1 image, `+pss_run=entry_a`: prints `Hello World!`, passes.
- Unknown action: `no exported action 'nope_a'; exported: pss_top::entry_a`.
- A4: `+pss_run=a4_a:sz=7,ch=2` runs with those values; `sz=100` against
  `sz in [1..64]` fails as a solve error naming the source line.
- B2 image: register writes/reads reach the platform at the right addresses.
- pyvm's own `message()` lines and SV `$display` lines interleave out of
  order (separately buffered).

The C engine (rejected, see the plan) also ran Lab 1 via `zsp_rt_bc_ctxt.call`,
but serves no `root_candidate`/`new_obj`, so no `make_root`/`traverse`/overrides,
and drops `message(LOW)` at its default verbosity 0.

## Third pass: pssc-debug 772043c (`+pssvm.*` plusargs)

`top_vm.sv` now uses `pssvm::load()` (image from `+pssvm.img`),
`vm.option("root", ...)` and `vm.runs()` (`+pssvm.run=a:f=v;b:...`).
All pass: Lab 1; two runs in one `+pssvm.run`; overrides; conflicting
override fails with the source line; B2 register traffic; unknown action;
`+pssvm.seed` reproducible (seed 1 twice gives the same values).

- `option()`'s value is an SV `output` argument, so it is written even when
  the option is absent: read into a temporary, or a default is clobbered.
- `platform=fake` (now the pyvm default under SV) backs only pssunit's
  back-door reads; bus accesses still reach the bench's platform.
- `message()` lines still print ahead of the `$display` lines around them.
- `make_root` is still under "for generated packages ... not testbenches".

## `pssc sv-api`: the typed bench API (pssc-debug 772043c)

`pssc sv-api IMAGE.zbc -o pss_top_rt_pkg.sv` generates, per root `T`:
`T_imp_if` (each import: target -> task, solve -> function; memory via
`pss_mem_if`), `T_imp_base #(BaseT = pssvm_void)` (every import "not
implemented"; `BaseT` may be a `uvm_object`), `T_vm_plat` (the by-name
connector: `case (req.name)` onto the import object's methods),
`T_exp_if` (a task per exported action, plus `vm()` for the by-name API)
and `T_rt::create(vm, imp)`, the supported way to make the root.
Compile after `zsp_rt_bc_pkg`, `pssvm_pkg` and `pssc_reg_pkg`
(`pssc/share/sv/pssc_reg_pkg.sv`, shipped).

Run (logs/svapi/imp_top.sv, A6c image): the bench's import class
(`extends pss_top_imp_base`, overriding `bench_pick`/`bench_note`) serves
both imports; `create` then `a6c_a()` pass. An image with another API is
refused: "the image's API (hash ...) is not the one this package was
generated from". (`vm.error()` is empty after that refusal; only the
PSSVM-ERROR line says why.)

What the API hash covers, from five images of the same root:

| Image | Hash |
|---|---|
| A6c, export `pss_top::*` | 66ea186e… |
| A6c, export only `a6c_a` | 66ea186e… (same: the export list isn't in it) |
| A6c + one more action, same imports | b11c5175… (changed) |
| A6c + one more import | bc70ee55… (changed) |
| Lab 1 | e37fb4cc… |

So the package belongs to one model: any action added or changed in a lab
means regenerating it and recompiling the bench (about 50 s for the UVM
image). No pssc dv-flow task wraps sv-api (the example has its own
`SvApi` pytask); `pssc.Image` builds the image only.

## Separate import and entry hashes (local change, uncommitted)

Made in `packages/zuspec-be-bc` (at d405565) and `packages/pssc` (at
772043c), 2026-11-28, so a package `pssc sv-api` generates binds to an
image's *imports*, not to its whole API:

- zuspec-be-bc `model.py`: `import_api_of`, `import_hash_of` (each declared
  user import's qualified name and signature; no fn_id or API id, which
  move between builds; builtin APIs and a host's own excluded) and
  `entry_hash_of` (one entry's signature). `api_hash` is unchanged (reload
  still uses it).
- zuspec-be-bc runtime API (`rt_bc_api.py`, SV regenerated): `import_hash()`
  and `entry_hash(sym)`, served by the shim (`HOST_APIS` names the APIs the
  engine serves itself). The C engine refuses both (base defaults).
- pssc `image_api.RootApi`: `import_api` (declared imports, less
  pssunit_pkg), `import_hash`, `Export.hash`.
- pssc `pssvm_pkg.sv`: `make_root(type, plat, import_hash)` checks the
  import hash; new `check_entries({"<sym> <hash>", ...})` releases the root
  and names every typed entry missing or changed.
- pssc `sv-api`: `T_imp_if` is the import API (declared imports, reached or
  not; the base class defaults the rest), `create` passes the import hash
  and checks each typed entry (exports and constructor). `py-api` /
  `pssvm.create` the same (`import_hash=`, `entries=`).
- Tests: `test_sv_api.py` (new `test_import_hash_is_the_imports_alone`),
  `test_pssvm_py.py` updated. 17/17 there, 25/25 in zuspec-be-bc's
  `test_rt_bc_api.py`/`test_model.py`; `test_pssvm_shim.py` 23/24, the
  one failure a test-layout path (`test_bc_exec_ids` looks for
  `pssc/packages/zuspec-be-bc`), not this change.

End to end in SV (`logs/svapi/e2e.sh`), one package generated from A6c:

| Image | Result |
|---|---|
| A6c | runs |
| A6c + an action | runs (was refused) |
| A6c + an import | refused: import API hash, both named |
| A6c with the typed action renamed | refused: `a6c_a (not in the image)` |

The UVM suite rebuilds against the changed runtime and passes 5/5.

## The bench on a platform package (2026-11-28)

The bench no longer makes the root itself (`$cast` to `pssvm_vm`,
`make_root`). The flow generates the platform's typed package and the vseq
uses it:

- `src/pss/flow.yaml` `pss-plat-src`: `pss_top.pss` alone, the platform's
  part of the model (the root's declaration; later, the imports the bench
  serves).
- `tests/uvm/flow.yaml` `pss-plat-api` (`pssvm_tasks.PssvmSvApi`): `pssc
  build` of that, without exports, then `pssc sv-api` to
  `pss_top_rt_pkg.sv`. It needs `pssvm-rt` only so that it compiles after
  the runtime. `pssvm-rt` now also emits `pssc_reg_pkg.sv`, which every
  generated package imports.
- `pss_run_vseq.svh`: `wb_dma_pss_imp extends pss_top_imp_base
  #(uvm_object)` (read32/write32 to the RAL); `pss_top_rt::create(vm, imp)`;
  actions still run by name (`vm.runs`, `vm.traverse`). `+pssvm.root` is
  gone: the package fixes the root.
- The old `message()` override was dead code: pyvm prints `message()`
  itself, and sv-api's connector doesn't route it to the import object.

Suite 5/5. Against the same bench build (`logs/platneg/run.sh`):

| Lab image | Result |
|---|---|
| entry_a + `extra_a` | loads; `+pssvm.run=entry_a;extra_a` runs both |
| entry_a + `lab_pkg::bench_poke` import | refused at `create`: import API hash |

Observations:
- pssc's refusal text said "run pssc sv-api on this image": right for a
  package generated per image, wrong advice for a platform package, where
  the cause is a lab declaring an import the bench doesn't serve. Fixed
  (below).
- After `uvm_fatal`, Verilator runs the current thread on to its next
  suspension, so the vseq's `traverse` still ran and printed `no root`.
  Noise only; the vseq now returns after the fatal.
- A component-scope `import target function` must be `static` (PSS019);
  the platform's imports belong at package scope.

## Refusals that name the imports (2026-11-28)

The package now carries its imports one at a time (qualified name and
signature hash) beside the import API hash, and the image gives its own
(`import_sigs()`). When the hashes differ, `make_root` diffs the two:

- an import the image declares and the package doesn't serve:
  `lab_pkg::bench_poke (not served)`;
- one the package serves with another signature: `(signature differs)`;
- one the package serves and the image doesn't declare: no mismatch, so
  the image loads. The connector dispatches by name, so an import served
  and never called costs nothing.

The bench's refusal now reads:

```
PSSVM-ERROR: pss_top: the image declares imports this package does not serve:
lab_pkg::bench_poke (not served). The package serves the imports of the PSS it
was generated from; either the testbench serves these too (declare them there
and regenerate the package with pssc sv-api), or the image must not declare them
```

Found while doing it: a platform with no imports emitted an empty list,
which `make_root` first read as "no list given". `""` now means "serves
none" (no older package passes the list's absence differently: the
import-hash change itself is uncommitted).

Checks: pssc and be-bc unit tests 65 passed, 1 skipped (mypy), and 1 known
layout failure (`test_bc_exec_ids`'s `abi_script` path). SV end to end
(`logs/svapi/e2e.sh`) adds a package generated from the image with one more
import, which runs the A6c image. Bench suite 5/5;
`logs/platneg/run.sh` as above.
