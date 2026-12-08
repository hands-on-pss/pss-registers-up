# Changes

What changed for someone working through the labs, by version. How versions
are numbered and cut: [RELEASING.md](RELEASING.md).

## Unreleased (1.0.0)

The first release of the lab material.

- **Labs 01-14**, each with a starting point, a solution and a test suite
  (`dfm run labNN.tests`): Hello World, memory-mapped access, registers by
  name, sequences as functions, actions and constraints, activities, reuse,
  resources, state, memory, buffers, coverage, portability (the same PSS on a
  host and an embedded C target) and a system-level lab.
- **The platform** the labs build on: the `wb_dma` RTL, its SystemRDL
  register description, the UVM bench that runs a lab's PSS, the C runtime
  for lab 13, and the dv-flow build that ties them together.
- **Tools**: `tools/mk-start.py` (a lab's starting point) and
  `tools/under-the-hood.py` (the commands each lab runs, for its page).
- **The docs site**, <https://hands-on-pss.github.io/pss-registers-up/>:
  a page per lab, the platform and a reference.

Tool versions: filled in on the release commit (pssc, zuspec-*, pssparser,
dv-solve, dv-flow-*, the DUT and VIP commits, Verilator with UVM).
