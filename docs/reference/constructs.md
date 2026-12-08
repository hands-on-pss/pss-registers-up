# Constructs by lab

Each PSS construct the series uses, and the lab that explains it. Later
labs use it without explaining it again. The links go to each lab's
"The construct, explained" section.

## Model structure

| Construct | What it does | Lab |
|---|---|---|
| `component`, `pss_top` | the tree of components; the platform declares the root | [01](../labs/01-hello/index.md#the-construct-explained) |
| `extend component pss_top { ... }` | adds to a component from another file | [01](../labs/01-hello/index.md#the-construct-explained) |
| `action`, `exec body` | a unit of behavior and the code it runs | [01](../labs/01-hello/index.md#the-construct-explained) |
| `message()` (`std_pkg`) | prints at a verbosity level | [01](../labs/01-hello/index.md#the-construct-explained) |
| exported actions | the image's `--export-action`: what the bench may run | [01](../labs/01-hello/index.md#the-construct-explained) |
| component instances and arrays | a component held twice, `dma_engine_c dmas[2]` | [14](../labs/14-system/index.md#the-construct-explained) |
| actions in a component, `comp` | an action runs on one instance of its component | [14](../labs/14-system/index.md#the-construct-explained) |

## Memory and registers

| Construct | What it does | Lab |
|---|---|---|
| `transparent_addr_space_c`, regions, handles | name fixed bus addresses | [02](../labs/02-mmio/index.md#the-construct-explained) |
| `exec init_up` | runs once when the component tree is built | [02](../labs/02-mmio/index.md#the-construct-explained) |
| `read32`, `write32` (`addr_reg_pkg`) | a bus access at a handle | [02](../labs/02-mmio/index.md#the-construct-explained) |
| `reg_c`, `reg_group_c`, `set_handle` | the register model generated from SystemRDL | [03](../labs/03-registers/index.md#the-construct-explained) |
| `read`/`write`, `read_val`/`write_val` | a register access by field struct, or as one value | [03](../labs/03-registers/index.md#the-construct-explained), [13](../labs/13-portability/index.md#the-construct-explained) |
| registers placed per instance | `bind_base` gives each engine its own base | [14](../labs/14-system/index.md#the-construct-explained) |
| allocatable regions, traits, claims | the model picks addresses for transfers | [10](../labs/10-memory/index.md#the-construct-explained) |

## Functions and interrupts

| Construct | What it does | Lab |
|---|---|---|
| component functions | register sequences with parameters, locals, loops | [04](../labs/04-sequences/index.md#the-construct-explained) |
| `channel_c` (`sync_pkg`), `try_put`, `get` | wait for an event | [04](../labs/04-sequences/index.md#the-construct-explained) |
| `notify_irq` | the handler the bench calls on an interrupt | [04](../labs/04-sequences/index.md#the-construct-explained), [05](../labs/05-actions/index.md#the-construct-explained) |
| `notify_irq(int irq)` | a handler told which line rose | [14](../labs/14-system/index.md#the-construct-explained) |

## Randomization and scenarios

| Construct | What it does | Lab |
|---|---|---|
| `rand` fields, `constraint` | values the solver picks within limits | [05](../labs/05-actions/index.md#the-construct-explained) |
| `exec post_solve` | code that runs after the fields are solved | [05](../labs/05-actions/index.md#the-construct-explained) |
| `do ... with { ... }` | traverse an action under extra constraints | [05](../labs/05-actions/index.md#the-construct-explained) |
| activities: `sequence`, `parallel`, `repeat`, `select`, `if`, `schedule` | the order of the actions a compound action runs | [06](../labs/06-activities/index.md#the-construct-explained) |
| inheritance, `super` | an action built on another | [07](../labs/07-reuse/index.md#the-construct-explained) |
| action handles, compound actions | traverse a named sub-action | [07](../labs/07-reuse/index.md#the-construct-explained) |
| `override` (type and instance) | replace an action under a compound action | [07](../labs/07-reuse/index.md#the-construct-explained) |

## Resources and flow objects

| Construct | What it does | Lab |
|---|---|---|
| `resource`, `pool`, `bind` | a limited set of things actions claim | [08](../labs/08-resources/index.md#the-construct-explained) |
| `lock`, `share` | claim a resource alone or with others | [08](../labs/08-resources/index.md#the-construct-explained) |
| pools bound in a component | each instance has its own pool | [14](../labs/14-system/index.md#the-construct-explained) |
| `state`, `initial` | a value that persists between actions | [09](../labs/09-state/index.md#the-construct-explained) |
| `input`, `output` | what an action reads and writes | [09](../labs/09-state/index.md#the-construct-explained), [11](../labs/11-buffers/index.md#the-construct-explained) |
| action inference | the tool adds the action an input needs | [09](../labs/09-state/index.md#the-construct-explained), [11](../labs/11-buffers/index.md#the-construct-explained) |
| `buffer` | data one action writes and a later one reads | [11](../labs/11-buffers/index.md#the-construct-explained) |

## Coverage and targets

| Construct | What it does | Lab |
|---|---|---|
| `covergroup`, `coverpoint`, bins, `cross` | what the runs covered | [12](../labs/12-coverage/index.md#the-construct-explained) |
| extending an action | add a covergroup without changing the action | [12](../labs/12-coverage/index.md#the-construct-explained) |
| `pssc cov` | report and gaps from traced runs | [12](../labs/12-coverage/index.md#the-construct-explained) |
| `pssc compile -t c-host` / `c-embedded` | the scenario as C | [13](../labs/13-portability/index.md#the-construct-explained) |
