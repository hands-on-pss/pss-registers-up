"""T1 doubles for probes M1/M2: several wb_dma engines on one bus.

``WbDmaMulti`` holds ``N`` copies of ``dma_platform.WbDma``, engine ``e`` at
``WbDma.BASE + STRIDE * e``, each with its own registers, memories and
interrupt lines. Accesses go to the engine whose block holds the address;
anything else is the platform's own memory. Engine ``e``'s inta/intb are
interrupts ``2e``/``2e+1``; every one runs the root's single ``notify_irq``
(the VM passes the handler no number), so the handler must look at every
engine. Each engine serves its own lines as WbDma does (one handler call per
line at a time; again when it ends if the line is still high). Lines the
double prints start with ``E<e> `` (``E1 DMA ch2 ...``, ``E0 IRQ 0 ...``).
"""
import contextlib
import io

import pssc.testing.vm as pv

from dma_platform import WbDma


class _Engine(WbDma):
    def __init__(self, idx: int, base: int, owner: "WbDmaMulti"):
        super().__init__()
        self.idx, self.BASE, self.owner = idx, base, owner

    @property
    def ctx(self):
        return self.owner.ctx

    @ctx.setter
    def ctx(self, v):
        pass

    def _prefixed(self, fn, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            r = fn(*args)
        for line in buf.getvalue().splitlines():
            print("E%d %s" % (self.idx, line))
        return r

    def _serve(self, irq: int) -> None:
        # called inside an access (output already prefixed) or from
        # _served (prefixed by its callback)
        print("IRQ %d src=0x%x" % (irq, self.line[irq]))
        ctx = self.ctx
        if ctx is None:
            return
        call = ctx.raise_irq(2 * self.idx + irq)
        if call is None:
            return
        self.serving[irq] = True
        call.on_done(lambda call, req: self._prefixed(self._served, irq))


class WbDmaMulti(pv.Platform):
    N = 2
    STRIDE = 0x1_0000

    def __init__(self):
        super().__init__()
        self.ctx = None
        self.engines = [_Engine(e, WbDma.BASE + self.STRIDE * e, self)
                        for e in range(self.N)]

    def _engine(self, addr: int):
        for e in self.engines:
            if e._offset(addr) is not None:
                return e
        return None

    def _read(self, width: int, addr: int) -> int:
        e = self._engine(addr)
        if e is None:
            return super()._read(width, addr)
        return e._prefixed(e._read, width, addr)

    def _write(self, width: int, addr: int, data: int) -> None:
        e = self._engine(addr)
        if e is None:
            return super()._write(width, addr, data)
        return e._prefixed(e._write, width, addr, data)


class WbDmaQuad(WbDmaMulti):
    N = 4
