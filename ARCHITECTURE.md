# Architecture

## Rules

- One job per class.
- The CPU never prints; it returns a result and main.py prints it.
- Cache has the same read/write interface as Memory and sits in front of it.
  The CPU only talks to the Cache.

## Modules

| Module | Class / functions | Responsibility |
| --- | --- | --- |
| errors.py | AssemblyError, MemoryAccessError, CycleLimitError | Named failure types |
| instruction.py | Instruction (dataclass) | op, rd, rs, rt, imm, line_no, text |
| assembler.py | parse_program, parse_memory_file | Two-pass parse; resolves labels; raises AssemblyError |
| registers.py | RegisterFile | 8 registers; R0 hardwired to 0 |
| memory.py | Memory | 256 words; alignment and range checks |
| cache.py | Cache | Direct-mapped, write-through; on/off/flush; hit/miss counters |
| cpu.py | CPU | PC, step(), run(max_cycles), 32-bit wrap |
| main.py | none | argparse, load files, run, print output |

## Layout

```
main.py
cpu_sim/  (errors, instruction, assembler, registers, memory, cache, cpu)
programs/
tests/
```
