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

## Execution loop

step():

1. Fetch: index = pc // 4; error if outside 0..len(program)-1
2. Decode: look up handler by op in a dict
3. Execute: next_pc = pc + 4 by default; handler may override
4. Commit: cycle += 1; pc = next_pc (unless halted)
5. Return a StepResult (cycle, pc, instruction text, effect text)

| Instruction | Execute rule | Next PC |
| --- | --- | --- |
| ADD / SUB | Rd = wrap32(Rs +/- Rt) | pc + 4 |
| ADDI | Rt = wrap32(Rs + imm) | pc + 4 |
| SLT | Rd = 1 if Rs < Rt (signed) else 0 | pc + 4 |
| BNE | none | (pc + 4) + imm * 4 if Rs != Rt, else pc + 4 |
| J | none | imm * 4 |
| JAL | R7 = pc + 4 | imm * 4 |
| LW | Rt = cache.read(Rs + imm) | pc + 4 |
| SW | cache.write(Rs + imm, Rt) | pc + 4 |
| CACHE | 0 = off, 1 = on, 2 = flush | pc + 4 |
| HALT | halted = True | PC stays on HALT |

## Decisions

- next_pc is set once, at the end of step().
- Fetch range check prevents negative indexes wrapping around.
- Cycle 1 is the first instruction; HALT counts as a cycle.
- run(max_cycles) raises CycleLimitError at the limit.
- The assembler validates register numbers and CACHE codes; the CPU does not.
