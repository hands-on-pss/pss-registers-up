#!/bin/bash
# op-model-c driver from a probe's PSS, built with the strict flags
# docs/op-model-c-embedded.md recommends, run on the probe's host_main.c.
#   L1b-op-model-c/run-opm.sh [NAME PSS DIR CHECK [pssc options...]]
# Default: L1b. Logs: logs/L1-c/NAME/. PSS_EXTRA: more PSS files to compile
# before PSS (L1b-wrap: the peakrdl wrapper).
set -u
name=${1:-L1b} pss=${2:-L1b-op-model-c/dma_drv.pss} dir=${3:-L1b-op-model-c}
check=${4:-L1b done ch=2 csr=0x00000818}; shift $(( $# < 4 ? $# : 4 ))
here=$(cd "$(dirname "$0")/.." && pwd)
top=$(cd "$here/../.." && pwd)
if [ -n "${PSSC_DEBUG:-}" ]; then PSSC_SRC=$PSSC_DEBUG; PSSC_PY=$PSSC_DEBUG/packages/python/bin/python; fi
PSSC_SRC=${PSSC_SRC:-$top/packages/pssc}
py=${PSSC_PY:-$top/packages/python/bin/python}
pssc() { PYTHONPATH=$PSSC_SRC/src:$here "$py" -m pssc "$@"; }
cd "$here"; o=logs/L1-c/$name; rm -rf "$o"; mkdir -p "$o"
step() { printf '%-10s %-11s %-7s %s\n' "$name" op-model-c "$1" "$2"; }
pssc compile -t op-model-c --root dma_drv_c --prefix dma --link-style vtable \
    --lifecycle static --addr-bits 32 --emit-stubs "$@" -o "$o/gen" \
    gen/wb_dma_regs_pkg.pss ${PSS_EXTRA:-} "$pss" > "$o/gen.log" 2>&1 \
    || { step gen "FAIL: $(grep -m1 error "$o/gen.log")"; exit 1; }
step gen ok
gcc -std=c99 -Wall -Wextra -Werror -I"$o/gen" -o "$o/run" "$o/gen/dma.c" "$o/gen/dma_stubs.c" \
    "$dir/host_main.c" > "$o/cc.log" 2>&1 \
    || { step cc "FAIL: $(grep -m1 error "$o/cc.log")"; exit 1; }
step cc ok
gcc -std=c99 -Wall -Wextra -Werror -ffreestanding -Os -I"$o/gen" -c "$o/gen/dma.c" -o "$o/dma_free.o" >> "$o/cc.log" 2>&1 \
    && step free "ok: -ffreestanding; undefined: $(nm -u "$o/dma_free.o" | awk '{print $2}' | tr '\n' ' ')" \
    || step free "FAIL: $(grep -m1 error "$o/cc.log")"
./"$o/run" > "$o/run.log" 2>&1; rc=$?
step run "exit $rc; $(grep -c '^BUS' "$o/run.log") accesses"
grep -q "^$check" "$o/run.log" || { step check "FAIL: no line '$check'"; exit 1; }
step check ok
