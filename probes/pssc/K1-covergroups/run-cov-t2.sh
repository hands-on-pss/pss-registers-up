#!/bin/bash
# K1 coverage at T2: the bench case pss_run_cov (tests/uvm/flow.yaml) runs
# k1_a with +pssvm.trace=traces; bin its trace with pssc cov from-trace and
# merge it with the T1 runs' (run-cov.sh first). Bench first:
#   cd tests/uvm && direnv exec . dfm run tests --tests pss_run_cov
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
top=$(cd "$here/../.." && pwd)
PSSC_SRC=${PSSC_SRC:-$top/packages/pssc}
py=${PSSC_PY:-$top/packages/python/bin/python}
pssc() { PYTHONPATH=$PSSC_SRC/src:$here "$py" -m pssc "$@"; }
t1=$here/logs/K1-cov; out=$here/logs/K1-cov-t2; mkdir -p "$out"
case=$(ls -td "$top"/rundir/*.uvm-tests.pss_run_cov_* 2>/dev/null | head -1)
img=$(ls "$top"/rundir/*.uvm.pss-img-k1/*.zbc 2>/dev/null | head -1)
[ -d "$case/traces" ] && [ -n "$img" ] || { echo "no bench run: run case pss_run_cov first"; exit 1; }
pssc cov from-trace "$case/traces" --image "$img" -o "$out/sim.json" > "$out/from-trace.log" 2>&1; echo "from-trace json: $?"
pssc cov from-trace "$case/traces" --image "$img" -o "$out/sim.cdb" >> "$out/from-trace.log" 2>&1; echo "from-trace cdb: $?"
pssc cov merge "$t1/merged.json" "$out/sim.json" -o "$out/all.json" > "$out/merge.log" 2>&1; echo "merge json: $?"
pssc cov merge "$t1/merged.cdb" "$out/sim.cdb" -o "$out/all.cdb" >> "$out/merge.log" 2>&1; echo "merge cdb: $?"
pssc cov report "$out/sim.json" > "$out/report-sim.txt" 2>&1; echo "report sim: $?"
pssc cov report "$out/all.json" > "$out/report-all.txt" 2>&1; echo "report all: $?"
pssc cov gaps "$out/all.cdb" --kind cgbin > "$out/gaps.txt" 2>&1; echo "gaps: $?"
