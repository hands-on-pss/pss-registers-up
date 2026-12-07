#!/bin/bash
# T3 runner: pssc compile -t TARGET, compile the generated C and the
# zuspec-be-sw runtime with gcc, link, run. One line per step.
#   L1-c-scenario/run-c.sh NAME ROOT TARGET SRC...   (paths relative to probes/pssc)
# EXTRA_SRCS: more C files to build and link (a bus model), same flags.
# c-embedded*: a `free` step compiles the generated C -ffreestanding -Werror
# and lists the symbols it needs; embedded_main.c stands in for the platform.
# Logs and outputs: logs/L1-c/NAME/TARGET/.
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
top=$(cd "$here/../.." && pwd)
if [ -n "${PSSC_DEBUG:-}" ]; then PSSC_SRC=$PSSC_DEBUG; PSSC_PY=$PSSC_DEBUG/packages/python/bin/python; fi
PSSC_SRC=${PSSC_SRC:-$top/packages/pssc}
py=${PSSC_PY:-$top/packages/python/bin/python}
pssc() { PYTHONPATH=$PSSC_SRC/src:$here "$py" -m pssc "$@"; }
name=$1 root=$2 tgt=$3; shift 3
cd "$here"
o=logs/L1-c/$name/$tgt; rm -rf "$o"; mkdir -p "$o/gen" "$o/obj"
share=$("$py" -c 'import zuspec.be.sw as s, os; print(os.path.join(os.path.dirname(s.__file__), "share"))')
# pssc_solve.c (runtime solving) takes dv-solve's headers, the rest be-sw's:
# the two carry conflicting zsp_alloc.h files (as pssc's test_target_sw.py).
dvinc=$("$py" -c 'import dv_solve; print(" ".join("-I"+d for d in dv_solve.get_incdirs()))')
dvlib=$("$py" -c 'import dv_solve; print(dv_solve.get_libdirs()[0])')
step() { printf '%-10s %-11s %-7s %s\n' "$name" "$tgt" "$1" "$2"; }
if ! pssc compile -t "$tgt" --root-action "$root" -o "$o/gen" "$@" > "$o/gen.log" 2>&1; then
    step gen "FAIL: $(grep -m1 -iE 'error' "$o/gen.log" | cut -c1-150)"; exit 1; fi
step gen ok
fail=0
plat=
case $tgt in c-embedded*)
    # W8: the generated C needs no libc; list what the platform must supply
    for c in "$o"/gen/*.c; do
        # an unused presolved value (no body reads it) is allowed
        gcc -std=c99 -Wall -Wno-unused-but-set-variable -Werror -ffreestanding -fno-pic -I"$share/include" -I"$o/gen" ${EXTRA_CFLAGS:-} \
            -c "$c" -o "$o/obj/free_$(basename "${c%.c}").o" >> "$o/free.log" 2>&1 || fail=1
    done
    if [ $fail = 0 ]; then
        nm --defined-only "$o"/obj/free_*.o | awk 'NF==3 {print $3}' | sort -u > "$o/free.def"
        step free "ok: -ffreestanding; needs: $(nm -u "$o"/obj/free_*.o | awk 'NF==2 {print $2}' \
            | grep -v -e '^zsp_' -e '^_GLOBAL_OFFSET' | sort -u | comm -23 - "$o/free.def" | tr '\n' ' ')"
    else step free "FAIL: $(grep -m1 error "$o/free.log" | cut -c1-150)"; fail=0; fi
    rm -f "$o"/obj/free_*.o
    plat=L1-c-scenario/embedded_main.c;;
esac
for c in "$o"/gen/*.c "$share"/rt/*.c ${EXTRA_SRCS:-} $plat; do
    inc="-I$share/include"; [ "$(basename "$c")" = pssc_solve.c ] && inc=$dvinc
    gcc -c -w -g $inc -I"$o/gen" ${EXTRA_CFLAGS:-} "$c" -o "$o/obj/$(basename "${c%.c}").o" >> "$o/cc.log" 2>&1 || fail=1
done
[ $fail = 0 ] || { step cc "FAIL: $(grep -m1 'error' "$o/cc.log" | cut -c1-150)"; exit 1; }
step cc ok
if ! gcc -o "$o/run" "$o"/obj/*.o ${EXTRA_OBJS:-} -L"$dvlib" -ldv_solve -Wl,-rpath,"$dvlib" ${EXTRA_LDFLAGS:-} > "$o/ld.log" 2>&1; then
    step ld "FAIL: $(grep -m1 -E 'undefined|error' "$o/ld.log" | cut -c1-150)"; exit 1; fi
step ld ok
timeout 20 "$o/run" 1 > "$o/run.log" 2>&1; rc=$?
step run "exit $rc; $(wc -l < "$o/run.log") lines"
