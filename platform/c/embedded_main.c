/* What a bare-metal platform supplies beside c-embedded's generated C, here
 * on the host so lab.CRun can run it: the entry call, pssc_message and
 * pssc_fatal (pssc_env.h). The bus is dma_bus.c. */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

void pssc_run(int seed);

void pssc_message(const char *fmt, ...) {
    va_list ap; va_start(ap, fmt); vprintf(fmt, ap); va_end(ap);
    fputc('\n', stdout);
}

void pssc_fatal(int status) { exit(status); }

int main(int argc, char **argv) {
    pssc_run(argc > 1 ? atoi(argv[1]) : 1);
    return 0;
}
