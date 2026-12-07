#!/bin/bash
# pssc compliance suites against packages/.
#   probes/pssc/gate/comp.sh [OUTDIR]     default OUTDIR: probes/pssc/logs/comp-<date>
# Then: python3 probes/pssc/gate/cmp.py <baseline dir> OUTDIR
# Baseline: probes/pssc/logs/land (2026-11-29, after the landing).
set -u
top=$(cd "$(dirname "$0")/../../.." && pwd)
out=${1:-$top/probes/pssc/logs/comp-$(date +%Y%m%d-%H%M)}
mkdir -p "$out"; out=$(cd "$out" && pwd)
cd "$top/packages/pssc"
for t in test_bc_package_function_scope test_compliance_bc test_compliance_op_model_py test_compliance_op_model_sv test_corpus_claim_calibrated test_corpus_lookahead_calibrated test_enum_oracle test_fault_kill test_handoff_roundtrip test_solve_cache_equivalence test_zuspec_bc_cli test_compliance_bc_sim; do
  f=tests/compliance/$t.py; [ -f "$f" ] || continue
  env -u FORCE_COLOR direnv exec "$top" python -m pytest -q --no-header "$f" -p no:cacheprovider \
      --junitxml="$out/comp-cur-$t.xml" > "$out/comp-cur-$t.log" 2>&1
  echo "$t: $(tail -1 "$out/comp-cur-$t.log")"
done
