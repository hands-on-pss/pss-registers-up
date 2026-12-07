#!/bin/bash
# Every chapter 13 (T3) run, one line per step. Logs: logs/L1-c/.
#   L1   the lab scenario (L1-c-scenario/probe.pss) as a scenario program,
#        c-host and c-embedded
#   L1m  the ladder that finds where the scenario generator stops
#        (logs/L1-c/t0/*.pss): no body; a body with message; locals and
#        loops; a component function; a register write from a body
#   L1b  the same register programming as an op-model-c driver, polled
#        (L1b-wrap: through the peakrdl wrapper and its exec init_up)
#   irq  C2-irq as a scenario program: the platform raises the interrupt
#        (irq_bus.c), the generated yield_() serves it (W5); run.log is
#        checked against L1-c-scenario/irq-expected.txt
#   l2-tmpl  L2: a C template exec body (`exec body C = "..."`) calls
#        dma_copy (L2-target-template/dma_copy.c) with the solved fields
#   L1c  the op-model-c driver, interrupt-driven (channel, --chan-wait poll)
#   L1c-sub  the same wait on a channel in a sub-component (bug 31)
cd "$(dirname "$0")/.."
G="gen/wb_dma_regs_pkg.pss gen/wb_dma_regs_pkg_top.pss"
t0=L1-c-scenario/ladder
for t in c-host c-embedded; do
    EXTRA_SRCS=L1-c-scenario/dma_bus.c ./L1-c-scenario/run-c.sh l1-lab pss_top::l1_a $t $G L1-c-scenario/probe.pss
    ./L1-c-scenario/run-c.sh l0-min pss_top::Top $t $t0/l0-min.pss
    ./L1-c-scenario/run-c.sh l1-body pss_top::Top $t $t0/l1-body.pss
    ./L1-c-scenario/run-c.sh l2b-locals pss_top::Top $t $t0/l2b-locals.pss
    ./L1-c-scenario/run-c.sh l2a-compfn pss_top::Top $t $t0/l2a-compfn.pss
    EXTRA_SRCS=L1-c-scenario/dma_bus.c ./L1-c-scenario/run-c.sh l2c-reg pss_top::A $t $G $t0/l2c-reg.pss
    EXTRA_SRCS=L2-target-template/dma_copy.c EXTRA_CFLAGS="-include $PWD/L2-target-template/dma_copy.h" \
        ./L1-c-scenario/run-c.sh l2-tmpl pss_top::l2_a $t L2-target-template/probe.pss
    EXTRA_SRCS=L1-c-scenario/irq_bus.c ./L1-c-scenario/run-c.sh irq pss_top::c2_a $t $G \
        ../../src/pss/pss_top.pss L1-c-scenario/irq.pss &&
    if diff -q L1-c-scenario/irq-expected.txt logs/L1-c/irq/$t/run.log > /dev/null; then
        printf '%-10s %-11s %-7s %s\n' irq $t check ok
    else printf '%-10s %-11s %-7s %s\n' irq $t check "FAIL: run.log differs"; fi
done
./L1b-op-model-c/run-opm.sh
# P4 W3: L1b through the peakrdl wrapper, its exec init_up binding the base.
PSS_EXTRA=gen/wb_dma_regs_pkg_top.pss ./L1b-op-model-c/run-opm.sh L1b-wrap \
    L1b-wrap/dma_drv_w.pss L1b-wrap
./L1b-op-model-c/run-opm.sh L1c L1c-op-model-irq/dma_irq.pss L1c-op-model-irq "L1c woken ch=2" \
    --chan-wait poll --yield import
# bug 31 (L-1): a channel in a sub-component (fixed in P4 W2); the ISR posts
# it from the first yield_().
./L1b-op-model-c/run-opm.sh L1c-sub L1-c-scenario/ladder/chan-sub.pss L1c-sub "L1c-sub woken" \
    --chan-wait poll --yield import
