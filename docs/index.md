# PSS Fundamentals, from the Registers Up

Fourteen hands-on labs that add the Portable Test and Stimulus Standard
(PSS) to a register-programmed device, the OpenCores WISHBONE DMA, one
construct at a time. Each lab runs in the same UVM bench, and each one takes
a job the test writer used to do by hand and hands it to the model: first the
register writes, then the sequencing, then the scheduling, the resource
bookkeeping, the data flow and the coverage.

The first lab is this small:

```{literalinclude} ../labs/01-hello/pss/pss_top/actions/entry_a.pss
:language: pss
:start-at: extend component pss_top
```

```{toctree}
:maxdepth: 2
:caption: Start here

intro/index
intro/approach
intro/setup
```

```{toctree}
:maxdepth: 2
:caption: The design

design/index
```

```{toctree}
:maxdepth: 2
:caption: The labs

labs/index
```

```{toctree}
:maxdepth: 2
:caption: Reference

reference/index
```
