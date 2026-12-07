# pssc's simulation shim (pssvm_dpi_shim, in pssc's share/py) on PYTHONPATH,
# for running a simulation image by hand (gdb, a probe's own script). `dfm run`
# doesn't need this: the pssvm-rt task passes the path to every case.
#
#   direnv exec . bash -c '. probes/pssc/env.sh; <simv> ...'
export PYTHONPATH=$(pssc sv-pssvm-path --py)${PYTHONPATH:+:$PYTHONPATH}
