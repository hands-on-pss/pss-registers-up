#!/bin/bash
# pssc unit suite against packages/ (the gate in docs/notes/working-profile.md §3).
#   probes/pssc/gate/unit.sh [OUTDIR]     default OUTDIR: probes/pssc/logs/unit-<date>
# Writes unit.log/unit.xml (main run) and lists.log/lists.xml. test_bc_lists
# runs separately under a wall-clock limit: its C-engine cases hang while
# be-bc can't read dv-solve's array blobs (P0.4). pytest-timeout is not
# used: it breaks the pssunit plugin tests.
set -u
top=$(cd "$(dirname "$0")/../../.." && pwd)
out=${1:-$top/probes/pssc/logs/unit-$(date +%Y%m%d-%H%M)}
mkdir -p "$out"; out=$(cd "$out" && pwd)
cd "$top/packages/pssc"
run() { env -u FORCE_COLOR direnv exec "$top" python -m pytest -q --no-header -p no:cacheprovider "$@"; }
# The suite runs in 4 pytest processes: one process grows past the 6 GB
# memory limit of the packet's job and is OOM-killed about halfway (step 50).
mapfile -t items < <(cd tests/unit && ls -d test_*.py */ | grep -v __pycache__ | sed 's|^|tests/unit/|; s|/$||')
n=${#items[@]}; per=$(( (n + 3) / 4 )); : > "$out/unit.log"; bad=0
for i in 0 1 2 3; do
  chunk=("${items[@]:$((i * per)):$per}"); [ ${#chunk[@]} = 0 ] && continue
  run "${chunk[@]}" --ignore tests/unit/integration/test_bc_lists.py \
      --junitxml="$out/unit$i.xml" > "$out/unit$i.log" 2>&1
  cat "$out/unit$i.log" >> "$out/unit.log"
  last=$(tail -1 "$out/unit$i.log"); echo "unit$i: $last"
  echo "$last" | grep -q '^=.* in [0-9.]*s' || { echo "unit$i: NO PYTEST SUMMARY (killed?)"; bad=1; }
done
timeout 900 bash -c "$(declare -f run); top=$top; run tests/unit/integration/test_bc_lists.py --junitxml='$out/lists.xml'" > "$out/lists.log" 2>&1
rc=$?; [ $rc = 124 ] && echo "lists: TIMED OUT (900 s; hang = P0.4)" || echo "lists: $(tail -1 "$out/lists.log")"
grep -h "^FAILED\|^ERROR" "$out/unit.log" "$out/lists.log" | sed -e 's/ - .*//' -e 's/^[A-Z]* //' | sort > "$out/failed.txt"
echo "failures listed in $out/failed.txt"
known=$(grep -v '^#' "$top/probes/pssc/gate/known-unit-failures.txt" | sort -u)
gone=$(comm -13 <(sort -u "$out/failed.txt") <(echo "$known"))
new=$(comm -23 <(sort -u "$out/failed.txt") <(echo "$known"))
[ -n "$gone" ] && printf 'known failures that now pass:\n%s\n' "$gone"
[ -n "$new" ] && { printf 'NEW failures:\n%s\n' "$new"; exit 1; }
[ $bad = 1 ] && { echo "gate: INCOMPLETE (a unit run did not finish)"; exit 2; }
echo "gate: no new unit failures"
