#!/bin/bash
# K1 coverage report: run the scenario (pss_top::k1_a) with pssc run --cov
# over several seeds, then report the covergroups (JSON, .cdb, pssc cov).
# Before pssc P2.4 (bug 35) this needed the pssunit wrapper in tests.pss.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
top=$(cd "$here/../.." && pwd)
if [ -n "${PSSC_DEBUG:-}" ]; then PSSC_SRC=$PSSC_DEBUG; PSSC_PY=$PSSC_DEBUG/packages/python/bin/python; fi
PSSC_SRC=${PSSC_SRC:-$top/packages/pssc}
py=${PSSC_PY:-$top/packages/python/bin/python}
pssc() { PYTHONPATH=$PSSC_SRC/src:$here "$py" -m pssc "$@"; }
out=$here/logs/K1-cov; mkdir -p "$out"; cd "$here"
src="gen/wb_dma_regs_pkg.pss gen/wb_dma_regs_pkg_top.pss ../../src/pss/pss_top.pss K1-covergroups/probe.pss"
for s in 1 2 3; do
  pssc run $src --root pss_top::k1_a --seed $s --platform py:dma_platform:WbDma \
      --cov "$out/seed$s.json" > "$out/run.seed$s.log" 2>&1; echo "run seed $s: exit $?"
  pssc run $src --root pss_top::k1_a --seed $s --platform py:dma_platform:WbDma \
      --cov "$out/seed$s.cdb" > "$out/runcdb.seed$s.log" 2>&1; echo "run cdb seed $s: exit $?"
done
pssc cov merge "$out"/seed*.json -o "$out/merged.json" > "$out/merge.log" 2>&1; echo "merge json: $?"
pssc cov merge "$out"/seed*.cdb -o "$out/merged.cdb" >> "$out/merge.log" 2>&1; echo "merge cdb: $?"
pssc cov gaps "$out/merged.cdb" --kind cgbin > "$out/gaps.txt" 2>&1; echo "gaps: $?"
pssc cov report "$out/merged.json" --json > "$out/report.json" 2>&1; echo "report: $?"
