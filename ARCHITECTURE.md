# Architecture

## Rules

- One job per class.
- The CPU never prints; it returns a result and main.py prints it.
- Cache has the same read/write interface as Memory and sits in front of it.
  The CPU only talks to the Cache.

## Modules

| Module | Class / functions | Responsibility |
| --- | --- | --- |
| errors.py | SimulatorError (base), AssemblyError, MemoryAccessError, CycleLimitError, ExecutionError | Named failure types; main.py catches SimulatorError once |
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

## Cache design

- Direct-mapped, 8 lines, 1 word per line (line count is a constructor parameter).
- Write-through, no write-allocate.
- word_number = addr // 4; line_index = word_number % 8; tag = word_number // 8.
- Cache off: reads and writes go straight to Memory; counters unchanged.
- CACHE 0 / 1 / 2 each invalidate all lines (prevents stale data).
- One hits and one misses counter for loads and stores; never reset during a run.
- last_access ("hit" / "miss" / "bypass") lets the CPU report cache status.
- Memory.check_address(addr) runs before any index maths (rejects negative,
  misaligned, out-of-range).
- Invariant: results are identical with the cache on or off.

## Phase 2 decisions

- An invalid register index raises ValueError: it signals a bug in the simulator,
  because the assembler already rejects bad registers in user programs.
- RegisterFile and Memory validate indexes and addresses explicitly, so Python's
  negative-index behaviour can never silently touch the wrong register or word.
- Memory stores values as given; the CPU wraps to 32 bits before writing.

## Phase 3 decisions

- The assembler is two-pass: pass 1 collects labels, pass 2 resolves them, so
  forward references work.
- BNE label offset = label_index - (BNE_index + 1); J/JAL label = label_index.
- The assembler imports wrap32 from cpu.py (for the memory init file).
- Unreadable files raise AssemblyError, so main.py catches SimulatorError once.

## Phase 4 decisions

- run(max_cycles, on_step) calls on_step(result) after every instruction, so the
  trace is visible even when the run ends in an error.
- Handlers return the effect text; step() sets _next_pc = pc + 4 before the handler
  runs, so branches (Phase 6) can override it.
- The fetch check requires an aligned PC and an in-range index.
- Writes to R0 are ignored and reported as "R0 unchanged".
- Instructions without a handler yet raise ExecutionError ("not supported yet").

## Phase 5 decisions

- Cache is a pass-through stub with its final interface (read, write, last_access);
  Phase 7 adds the real cache behind it. CPU creates Cache(Memory()) if none is given.
- Memory address = Rs + offset, not wrapped to 32 bits, so out-of-range addresses
  cannot alias to valid ones.
- MemoryAccessError from LW/SW is re-raised with the line number and instruction text.
- A failed instruction does not count as a cycle and changes neither PC nor memory.
- Cache hit/miss text in effects is added in Phase 7.

## Phase 6 decisions

- BNE, J and JAL set _next_pc; inside a handler self.pc is still the old PC.
- Branch and jump targets are not checked by the handler; the next fetch raises
  ExecutionError if the PC is outside the program. The jump itself counts as a cycle.
- JAL stores PC + 4 (a byte address) in R7. The ISA has no return instruction.
- Loop tests use an inline sum_to_n without its CACHE line; the real file is tested
  in Phase 7, together with a check that every instruction has a handler.
