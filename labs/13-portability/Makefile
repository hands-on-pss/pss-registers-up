# Lab 13 without dfm: the c-host run (`dfm run c-host`) as plain make.
#
#   cd labs/13-portability && direnv exec ../.. make       # build and run
#   make clean
#
# Four stages, the same commands `dfm run c-host` writes to its commands.sh:
#   1. peakrdl pss   the register package from the SystemRDL (platform/rdl)
#   2. pssc compile  the scenario as C (-t c-host), into build/gen
#   3. gcc           the generated C, the runtime (zuspec-be-sw) and the host
#                    model of the DMA (platform/c/dma_bus.c), linked with dv-solve
#   4. ./run SEED    the scenario; output in build/run.log
# Tools come from the environment (peakrdl, pssc, gcc, python); the runtime's
# and dv-solve's directories are asked of python, not hard-coded.

ROOT   := ../..
PLAT   := $(ROOT)/platform
BUILD  := build
ACTION := port
SEED   ?= 1
PYTHON ?= python

SHARE    := $(shell $(PYTHON) -c 'import os, zuspec.be.sw as m; print(os.path.join(os.path.dirname(m.__file__), "share"))')
SOLVE_I  := $(shell $(PYTHON) -c 'import dv_solve; print(" ".join("-I" + d for d in dv_solve.get_incdirs()))')
SOLVE_L  := $(shell $(PYTHON) -c 'import dv_solve; print(dv_solve.get_libdirs()[0])')

REGS := $(BUILD)/regs/wb_dma_regs_pkg.pss $(BUILD)/regs/wb_dma_regs_pkg_top.pss
PSS  := $(REGS) $(PLAT)/pss/pss_top.pss $(wildcard pss/pss_top/actions/*.pss)

# What pssc writes for root action pss_top::$(ACTION) (-t c-host).
GEN  := main pss_top pss_top__$(ACTION) pssc_bodies pssc_solve
RT   := $(notdir $(basename $(wildcard $(SHARE)/rt/*.c)))
OBJS := $(GEN:%=$(BUILD)/obj/%.o) $(RT:%=$(BUILD)/obj/%.o) $(BUILD)/obj/dma_bus.o

CFLAGS := -w -g

all: $(BUILD)/run.log
	@tail -1 $<

# 1. The register package (also emits wb_dma_regs_pkg_top.pss).
$(REGS) &: $(PLAT)/rdl/wb_dma_ch_regs.rdl $(PLAT)/rdl/wb_dma.rdl
	mkdir -p $(BUILD)/regs
	peakrdl pss $^ -t wb_dma_regs -o $(BUILD)/regs/wb_dma_regs_pkg.pss \
	    --emit-top --base-address 0x10000000 -P NUM_CH=4

# 2. The scenario as C.
$(BUILD)/gen/.done: $(PSS)
	rm -rf $(BUILD)/gen
	pssc compile -t c-host --root-action pss_top::$(ACTION) -o $(BUILD)/gen $(PSS)
	touch $@

# 3. Compile and link. pssc_solve.c (runtime solving) takes dv-solve's headers.
$(BUILD)/obj/pssc_solve.o: $(BUILD)/gen/.done
	mkdir -p $(dir $@)
	gcc -c $(CFLAGS) $(SOLVE_I) -I$(BUILD)/gen $(BUILD)/gen/pssc_solve.c -o $@

$(BUILD)/obj/%.o: $(BUILD)/gen/.done
	mkdir -p $(dir $@)
	gcc -c $(CFLAGS) -I$(SHARE)/include -I$(BUILD)/gen \
	    $(firstword $(wildcard $(BUILD)/gen/$*.c $(SHARE)/rt/$*.c $(PLAT)/c/$*.c)) -o $@

$(BUILD)/run: $(OBJS)
	gcc -o $@ $^ -L$(SOLVE_L) -ldv_solve -Wl,-rpath,$(SOLVE_L)

# 4. Run.
$(BUILD)/run.log: $(BUILD)/run
	./$(BUILD)/run $(SEED) > $@

clean:
	rm -rf $(BUILD)

.PHONY: all clean
