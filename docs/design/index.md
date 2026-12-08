# The design and the bench

The device the labs drive, the UVM bench it sits in, how a lab's PSS gets
into that bench, and the flow that builds and runs it all.

- [The DMA](dma.md): the wb_dma engine, its registers and a transfer.
- [The bench](testbench.md): the UVM environment and the one generic vseq.
- [How PSS gets in](pss-in-bench.md): the build, the engines and a run.
- [Flows](flows.md): what `dfm run tests` builds, and where outputs land.

```{toctree}
:maxdepth: 1

dma
testbench
pss-in-bench
flows
```
