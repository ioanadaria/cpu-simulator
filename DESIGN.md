# CPU Simulator: Design Decisions

A single-cycle, non-pipelined CPU simulator in Python. Each instruction completes before the next starts. Instructions are parsed into Python objects, not binary-encoded.

| Topic | Decision | Why |
| --- | --- | --- |
| Registers | 8 registers, R0-R7 | JAL writes R7 |
| R0 | Hardwired to 0; writes ignored | Standard MIPS behaviour, easy to test |
| Word size | 32-bit signed, wraps on overflow | Python ints are unbounded; a helper function emulates hardware |
| PC | Counts in bytes, starts at 0, +4 per instruction | Matches PC + 4 in the spec |
| Instruction memory | Python list; instruction at PC is program[PC // 4] | Keeps fetch simple |
| J / JAL target | Instruction index; PC = target * 4 | Matches the spec |
| BNE | PC = (PC + 4) + offset * 4 | Offset is relative to the next instruction |
| Data memory | Separate from instructions; 256 words; byte addresses, multiples of 4 | Stops LW/SW overwriting the program; bad access raises a clear error |
| Labels | Supported (e.g. loop:), resolved in a first pass | Avoids hand-counting BNE offsets |
| Safety | Max 10,000 cycles per run | Stops a bad loop hanging the simulator |
| Cache | Direct-mapped, write-through; CACHE 0/1/2 = off/on/flush | Simplest correct option |

## Out of scope

Pipelining, binary instruction encoding, multi-level cache, interrupts and exceptions beyond simple error messages.
