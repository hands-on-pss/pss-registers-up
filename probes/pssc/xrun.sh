#!/bin/bash
# Run each T1 probe from ONE .zbc image on both pyvm and the C engine
# (xengine.py); results in $OUT (default logs/xengine)/summary.jsonl.
# usage: xrun.sh [probe-prefix...]
here=$(cd "$(dirname "$0")" && pwd); P=$(cd "$here/../.." && pwd)
OUT=${OUT:-$here/logs/xengine}; mkdir -p "$OUT"
cd "$here"
: > "$OUT/summary.jsonl"
for d in */; do d=${d%/}; [ -f $d/probe.conf ] || continue
  if [ $# -gt 0 ]; then hit=0; for s in "$@"; do [[ $d == $s* ]] && hit=1; done; [ $hit = 1 ] || continue; fi
  PYTHONPATH=$P/packages/pssc/src:. timeout 600 $P/packages/python/bin/python "$here/xengine.py" $d "$OUT" > "$OUT/$d.log" 2>&1
  tail -1 "$OUT/$d.log" >> "$OUT/summary.jsonl"
done
