# pss-registers-up

Hands-on lab environment for applying PSS (Portable Test and Stimulus) to a
register-programmed device. The device is the OpenCores WISHBONE DMA/Bridge
engine (`freecores/wb_dma`); the register map is described in SystemRDL and
reaches the testbench as generated code.

**Docs:** <https://hands-on-pss.github.io/pss-registers-up/> -- the labs,
the platform they build on, and a reference (the same pages are in `docs/`).

The labs are in `labs/`, one directory per lab, each with a page in
[docs/labs/](docs/labs/index.md) that says what it teaches, how to start it and
how to run it. They all build on one platform (`platform/`): the RTL, the
register description, the UVM bench that runs a lab's PSS, and the dv-flow
build that ties them together.

**Version:** 1.0.0.dev0 (unreleased; see [CHANGES.md](CHANGES.md)). Releases
are tags `vX.Y.Z`; check one out to get the tool versions it was tested with.

## Setup

```bash
uvx ivpm update        # fetch tools, the DUT and the VIP into packages/
direnv allow           # put the tools on PATH (IVPM_PACKAGES, the venv, ...)
dfm run tests          # build and run the regression
```

## Running tests

```bash
dfm run tests-info                     # what cases and views exist -- builds nothing
dfm run tests                          # the platform self-tests and every lab's cases
dfm run tests --tests sw_copy          # one case; nothing else is even built
dfm run lab01.tests                    # one lab's cases
(cd labs/01-hello && dfm run tests)   # the same lab on its own, from its folder
dfm run smoke                          # the quick subset CI runs (sw_copy, each lab's first case)
dfm run labs-start                     # build every lab's starting point (exercises stubbed out)
dfm run tests -D engine=py             # run the PSS on pssc's Python VM instead of its C engine
dfm run tests -D build=dbg             # -O0 + waveform tracing
```

`-D build=dbg` leaves a `waves.fst` in each case's rundir, e.g.
`rundir/platform.uvm.uvm-tests.sw_copy_0/waves.fst`. Add
`-D hdlsim.vlt.trace_fmt=vcd` for VCD instead.

## Lint

```bash
dfm run lint-rtl                       # Verilator lint of the DUT
dfm run lint -D lint.update_baseline=true   # refresh lint-baseline.json
```

`wb_dma` is unmodified third-party RTL, so its existing findings are accepted in
`lint-baseline.json`; only new findings fail the run.

## CI

Every push and pull request runs `lint-rtl`, `smoke` (`sw_copy` and each
lab's first case), `labs-start`, `labs-c` (lab 13's generated C, built and
run), lab 13's Makefile, and the docs build (warnings as errors), on both GitHub and the project's Forgejo
mirror. Both forges run the same script, which also runs locally:

```bash
ci/run.sh                        # fresh ivpm venv + `ivpm update -d dev`, then the checks
CI_SKIP_BOOTSTRAP=1 ci/run.sh    # just the checks, using the packages/ you already have
```

The reports land in `ci-reports/`: a `dfm --report` bundle per check, the lint
SARIF and JSON, the smoke JUnit, and CTRF for lint and smoke (`ci-reports/ctrf/`). On
GitHub the CTRF files are rendered into the job summary; on Forgejo, which has
no job summary, the reports are folded into the log and uploaded as an
artifact.

CI installs the released pssc from PyPI (dep-set `dev`); `CI_DEP_SET=dev-src`
builds pssc and its libraries from git instead.

Prebuilt tools (Verilator, from edapack) come through the ivpm cache, which
both workflows keep between runs. It is saved under a key naming what it
holds (`ci/ivpm-cache-key.sh`), so a new tool release is fetched once and then
cached, and `ci/run.sh` prunes entries no run has used for 14 days.

## Layout

| Path | What |
|---|---|
| `labs/NN-name/` | One lab: its PSS (`pss/`), with the parts the reader writes marked as exercises, and its `flow.yaml` (image, cases, starting point) |
| `platform/pss/` | The platform's PSS: the root component every lab extends (`pss_top.pss`) |
| `platform/rdl/` | SystemRDL register description -- the source of truth for the register map, and what the UVM RAL and the PSS register package are generated from |
| `platform/rtl/` | The DUT fileset (the RTL itself is fetched by IVPM into `packages/wb_dma`) |
| `platform/uvm/` | The UVM environment (`env/`), scenarios and tests (`tests/`), the HDL/HVL tops (`tb/`), the bench's self-test PSS (`pss/`), and the tasks that build and run PSS images (`pssvm_tasks.py`) |
| `platform/system/` | The system-level bench lab 14 runs on |
| `platform/c/` | The C the portability lab (13) links its generated test code against |
| `platform/flow.yaml`, `platform/lab_tasks.py` | What a lab's `flow.yaml` builds on: `lab.Image`, `lab.Case`, `lab.Start` |
| `tools/` | `mk-start.py` makes a lab's starting point from its solution; `under-the-hood.py` refreshes the commands shown on the lab pages |
| `docs/` | The Sphinx site: introduction, one page per lab (`labs/`), the platform's design (`design/`), reference (`reference/`); `make -C docs html` |
| `flow.yaml` | The project: it inherits the `project.dv.uvm` archetype from [dv-flow-libproject](https://github.com/dv-flow/dv-flow-libproject), fills in its slots (`src-rtl`, `tests`, `smoke`, `lint-rtl`), and lists the labs |
| `ci/run.sh`, `ci/ivpm-cache-key.sh`, `.github/workflows/`, `.forgejo/workflows/` | CI (see CI) |
| `lint-baseline.json`, `lint-waivers.yaml` | Accepted DUT lint findings, and waivers (see Lint) |
| `docs/rtl-uvm-tb-design.md` | Notes on why the bench is shaped the way it is -- the device quirks it works around (older than the site; [docs/design/](docs/design/index.md) is current) |

## Where this lives

The origin of truth for this repository is Forgejo, not GitHub.

| | |
|---|---|
| Clone (anonymous, read-only) | `https://git.dvkit.org/pss-hands-on/pss-registers-up.git` |
| Issues and pull requests | <https://github.com/hands-on-pss/pss-registers-up> |

Releases are tags `vX.Y.Z` that pin the tool versions; see
[RELEASING.md](RELEASING.md).

## License

Apache-2.0. See [LICENSE](LICENSE).
