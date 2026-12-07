"""T1 platform double for probes I and J: WbDma plus a CPU view of the data RAMs
and external descriptors (USE_ED).

CPU view: the bench hangs one 32 KiB RAM on each DMA master port, and each
RAM decodes only its low 15 bits, so the DMA reaches both at 0..0x7fff and
picks one by SRC_SEL/DST_SEL. Software (PSS) sees them side by side:

    RAM if0 at M0 = 0x0000_0000 .. 0x0000_7fff
    RAM if1 at M1 = 0x0000_8000 .. 0x0000_ffff

so the DMA address of a CPU address is ``addr & 0x7fff``. CPU reads and writes
there go to the same word dicts (``ifmem``) the DMA copies between, and print
``MEM R|W <addr> <data>``.

USE_ED (csr bit 7), after the RTL (wb_dma_de.v LD_DESC1..5, wb_dma_ch_rf.v):
CHn_DESC holds the first descriptor's address (16-byte aligned; the low four
bits are ignored). A descriptor is four words read through interface 0:
+0 DESC_CSR (TOT_SZ[11:0], DST_SEL 16, SRC_SEL 17, INC_DST 18, INC_SRC 19,
EOL 20), +4 ADR0, +8 ADR1, +0xc NEXT. Each descriptor's copy runs in turn;
the list ends after the descriptor with EOL set. The bench's RTL is built
with ED off (hdl_top ``chN_conf = 4'h1``); it needs bit 2 (``4'h5``).
"""
import dma_platform as dp

USE_ED = 1 << 7
M0, M1, RAM_BYTES = 0x0000_0000, 0x0000_8000, 0x8000
MAX_DESCS = 64


class WbDmaMem(dp.WbDma):

    def _ram(self, addr: int):
        """(interface, DMA address) of a CPU address in a data RAM, or None."""
        for i, base in enumerate((M0, M1)):
            if base <= addr < base + RAM_BYTES:
                return i, addr - base
        return None

    def _read(self, width: int, addr: int) -> int:
        r = self._ram(addr)
        if r is None:
            return super()._read(width, addr)
        i, a = r
        sh = 8 * (a & 3)
        v = (self.ifmem[i].get(a & ~3, 0) >> sh) & ((1 << width) - 1)
        print("MEM R 0x%08x 0x%08x" % (addr, v))
        return v

    def _write(self, width: int, addr: int, data: int) -> None:
        r = self._ram(addr)
        if r is None:
            return super()._write(width, addr, data)
        i, a = r
        data &= (1 << width) - 1
        print("MEM W 0x%08x 0x%08x" % (addr, data))
        sh, m = 8 * (a & 3), ((1 << width) - 1) << 8 * (a & 3)
        w = self.ifmem[i].get(a & ~3, 0)
        self.ifmem[i][a & ~3] = (w & ~m) | (data << sh)

    def _transfer(self, ch: int, csr: int) -> int:
        if not csr & USE_ED:
            return super()._transfer(ch, csr)
        bank = 0x20 * (ch + 1)
        ptr = self.regs.get(bank + 0x18, 0) & ~0xF
        for n in range(MAX_DESCS):
            w = [self.ifmem[0].get(ptr + 4 * k, 0) for k in range(4)]
            print("DMA ch%d desc @0x%x csr=0x%08x adr0=0x%x adr1=0x%x next=0x%x"
                  % (ch, ptr, w[0], w[1], w[2], w[3]))
            dcsr = w[0]
            # the descriptor's sels and incs land in csr[4:1] (wb_dma_ch_rf.v)
            c = (csr & ~0x1E) | (((dcsr >> 16) & 0xF) << 1)
            self.regs[bank + 0x4] = (self.regs.get(bank + 0x4, 0) & ~0xFFF) | (dcsr & 0xFFF)
            self.regs[bank + 0x8], self.regs[bank + 0x10] = w[1], w[2]
            out = super()._transfer(ch, c & ~USE_ED)
            if out & dp.ERR:
                return out | (csr & USE_ED)
            if dcsr & (1 << 20):
                return (out & ~0x1E) | (csr & 0x1E)
            ptr = w[3] & ~0xF
        print("DMA ch%d descriptor list longer than %d" % (ch, MAX_DESCS))
        return self._err(ch, csr)
