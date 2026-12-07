"""T1 platform double for the pssc probes: the wb_dma core plus memory.

Run with ``pssc run ... --platform py:dma_platform:WbDma`` from this directory.

Register map as in src/rdl/wb_dma.rdl, at BASE (0x1000_0000; run.sh
generates the register wrapper with the same base. The bench's RAL map uses
0, but a register block at 0 trips pssc's "unbound" sanitizer): csr/int_msk/int_src at 0x00..0x10, channel n's bank at
0x20*(n+1). Writing a channel csr with CH_EN set runs the whole transfer at
once (TOT_SZ words, stepping by 4 when INC_SRC/INC_DST), then sets DONE and
clears CH_EN. Each interface's memory is a separate word dict (``ifmem``),
reached by the model only through the DMA or the back door.

Every register access is printed as ``BUS R|W <addr> <data>`` so probes can
check the bus traffic in their expected output.

Interrupts (C2, C3), as the RTL has them (wb_dma_ch_rf.v, wb_dma_rf.v): a
finished transfer latches INT_DONE in its csr whatever INE_DONE says, and
reading the csr clears it (rclr). A channel's interrupt is its INT_* ANDed
with its INE_* enables; INT_SRC_A/B read as INT_MSK_A/B ANDed with those.
inta_o/intb_o are LEVELS: high while INT_SRC_A/B is nonzero. The platform
serves a line the way the bench does (tests/uvm/tests/pss_run_vseq.svh): when
it is high and no handler call is running, it raises interrupt 0 or 1
(``ctx.raise_irq``; the VM runs the root's ``notify_irq``); when that call
ends, it looks at the line again and raises again if it is still high. A
channel finishing while a handler runs raises nothing of its own.

A transfer that reaches an address at or above MEM_BYTES (the bench RAM's
size; the bench answers such an access with a Wishbone error) aborts the
channel: ERR and INT_ERR, no DONE, CH_EN left set. ERR is cleared by a csr read, as in the
RTL (the RDL doesn't say so).

``WbDmaSlow`` (C1) keeps a started channel BUSY for ``LATENCY`` reads of its
csr before the transfer runs, so a completion poll has to loop.

Adapted from pssc-debug's examples/fw_wb_dma_uvm/tests/pss/wb_dma_model.py.
"""
from typing import Dict, List, Tuple

import pssc.testing.vm as pv

CH_EN, DST_SEL, SRC_SEL, INC_DST, INC_SRC = 1 << 0, 1 << 1, 1 << 2, 1 << 3, 1 << 4
BUSY, DONE, ERR = 1 << 10, 1 << 11, 1 << 12
STOP = 1 << 9
# csr bits software cannot write: busy, done, err, int_err/int_done/int_chk_done
HW_BITS = BUSY | DONE | ERR | (0x7 << 20)
INE_DONE = 1 << 18
INT_ERR, INT_DONE, INT_CHK_DONE = 1 << 20, 1 << 21, 1 << 22
INE_SHIFT, INT_SHIFT = 17, 20
INT_BITS = 0x7 << 20
NUM_CH = 4
# Each interface's RAM in the bench (tests/uvm/tb/wb_ram_slv.sv, 8192 words):
# an access at or above this ends in a bus error (D3).
MEM_BYTES = 0x8000


class WbDma(pv.Platform):
    BASE = 0x1000_0000
    SPAN = 0x20 * (NUM_CH + 1)

    def __init__(self):
        super().__init__()
        self.regs: Dict[int, int] = {}
        self.ifmem: List[Dict[int, int]] = [{}, {}]
        self.copies: List[Tuple[int, int, int, int, int, int]] = []
        self.line = [0, 0]              # inta_o, intb_o
        self.serving = [False, False]   # a handler call is running

    def _offset(self, addr: int):
        off = addr - self.BASE
        return off if 0 <= off < self.SPAN else None

    def _read(self, width: int, addr: int) -> int:
        off = self._offset(addr)
        if off is None:
            v = super()._read(width, addr)
        else:
            off &= ~3
            v = self._read_reg(off)
            self.log.append(("read", width, addr, v))
        print("BUS R 0x%08x 0x%08x" % (addr, v))
        if off is not None:
            self._update_irq()
        return v

    def _write(self, width: int, addr: int, data: int) -> None:
        data &= (1 << width) - 1
        print("BUS W 0x%08x 0x%08x" % (addr, data))
        off = self._offset(addr)
        if off is None:
            return super()._write(width, addr, data)
        off &= ~3
        self.log.append(("write", width, addr, data))
        ch, reg = off // 0x20 - 1, off % 0x20
        if ch < 0 or reg != 0:
            self.regs[off] = data
            self._update_irq()
            return
        old = self.regs.get(off, 0)
        csr = (data & ~(HW_BITS | STOP)) | (old & HW_BITS)
        # a csr write loads DONE with !CH_EN (wb_dma_ch_rf.v)
        csr = (csr & ~DONE) | (0 if data & CH_EN else DONE)
        if data & CH_EN:
            csr = self._transfer(ch, csr)
        self.regs[off] = csr
        self._update_irq()

    def _ch_int(self, n: int) -> int:
        """Channel ``n``'s enabled interrupt sources (INT_* & INE_*)."""
        csr = self.regs.get(0x20 * (n + 1), 0)
        return (csr >> INT_SHIFT) & (csr >> INE_SHIFT) & 0x7

    def _int_src(self, irq: int) -> int:
        """INT_SRC_A (irq 0) or INT_SRC_B (1)."""
        msk = self.regs.get(0x04 + 4 * irq, 0)
        return sum(1 << n for n in range(NUM_CH)
                   if msk >> n & 1 and self._ch_int(n))

    def _update_irq(self) -> None:
        """Follow inta_o/intb_o after an access; serve a high line."""
        for irq in (0, 1):
            self.line[irq] = self._int_src(irq)
            if self.line[irq] and not self.serving[irq]:
                self._serve(irq)

    def _serve(self, irq: int) -> None:
        """Raise ``irq`` and, when its handler call ends, look again."""
        print("IRQ %d src=0x%x" % (irq, self.line[irq]))
        ctx = getattr(self, "ctx", None)
        if ctx is None:
            return
        call = ctx.raise_irq(irq)       # the handler call (bug 6, fixed)
        if call is None:
            return                      # no handler: nothing to wait for
        self.serving[irq] = True
        call.on_done(lambda call, req: self._served(irq))

    def _served(self, irq: int) -> None:
        self.serving[irq] = False
        self.line[irq] = self._int_src(irq)
        if self.line[irq]:
            self._serve(irq)

    def _read_reg(self, off: int) -> int:
        if off in (0x0c, 0x10):        # int_src_a/b: no side effect
            return self._int_src((off - 0x0c) // 4)
        v = self.regs.get(off, 0)
        if off >= 0x20 and off % 0x20 == 0:   # a channel csr: INT_*, ERR are rclr
            self.regs[off] = v & ~(INT_BITS | ERR)
        return v

    def _done(self, ch: int, csr: int) -> int:
        """The csr after channel ``ch`` finishes: DONE, and INT_DONE and
        INT_CHK_DONE latched (the last chunk's end is a chunk done too; the
        enables gate only the interrupt, not the latch)."""
        return (csr & ~(CH_EN | BUSY)) | DONE | INT_DONE | INT_CHK_DONE

    def _transfer(self, ch: int, csr: int) -> int:
        bank = 0x20 * (ch + 1)
        n = self.regs.get(bank + 0x4, 0) & 0xFFF
        src, dst = self.regs.get(bank + 0x8, 0), self.regs.get(bank + 0x10, 0)
        ssel, dsel = int(bool(csr & SRC_SEL)), int(bool(csr & DST_SEL))
        sstep = 4 if csr & INC_SRC else 0
        dstep = 4 if csr & INC_DST else 0
        for i in range(n):
            s, d = src + i * sstep, dst + i * dstep
            bad = s if s >= MEM_BYTES else d if d >= MEM_BYTES else None
            if bad is not None:
                print("DMA ch%d bus error at 0x%x after %d words" % (ch, bad, i))
                return self._err(ch, csr)
            self.ifmem[dsel][d] = self.ifmem[ssel].get(s, 0)
        self.copies.append((ch, n, ssel, src, dsel, dst))
        print("DMA ch%d %d words if%d:0x%x -> if%d:0x%x"
              % (ch, n, ssel, src, dsel, dst))
        return self._done(ch, csr)

    def _err(self, ch: int, csr: int) -> int:
        """The csr after channel ``ch`` aborts on a bus error: ERR, and
        INT_ERR latched; no DONE, and CH_EN stays set (only a completion
        clears it, wb_dma_ch_rf.v; the bench reads 0x161019 in D3)."""
        return (csr & ~BUSY) | ERR | INT_ERR

    # ---- user imports used by the probes (A6) ----
    def bench_note(self, v: int) -> None:
        print("BENCH note 0x%x" % v)

    def bench_pick(self) -> int:
        print("BENCH pick")
        return 0x2a


class WbDmaSlow(WbDma):
    """A started channel reads BUSY for ``LATENCY`` reads of its csr; the
    next read finds the transfer done (C1: a completion poll must loop)."""
    LATENCY = 3

    def __init__(self):
        super().__init__()
        self.pending: Dict[int, int] = {}

    def _transfer(self, ch: int, csr: int) -> int:
        self.pending[ch] = self.LATENCY
        print("DMA ch%d started" % ch)
        return (csr & ~DONE) | BUSY

    def _read_reg(self, off: int) -> int:
        ch = off // 0x20 - 1
        if off >= 0x20 and off % 0x20 == 0 and ch in self.pending:
            if self.pending[ch] == 0:
                del self.pending[ch]
                self.regs[off] = super()._transfer(ch, self.regs[off] | CH_EN)
            else:
                self.pending[ch] -= 1
        return super()._read_reg(off)



# Doubles kept in their own files, reachable as ``py:dma_platform:<name>``
# (run.sh's ``platform=``). One table: a second module-level __getattr__
# would replace the first.
_ELSEWHERE = {
    "WbDmaMulti": "dma_platform_ghm",   # M1/M2: several engines
    "WbDmaQuad": "dma_platform_ghm",
    "WbDmaMem": "dma_platform_ij",      # I/J: CPU view of the RAMs, USE_ED
}


def __getattr__(name):
    if name in _ELSEWHERE:
        import importlib
        return getattr(importlib.import_module(_ELSEWHERE[name]), name)
    raise AttributeError(name)
