# Plan

## Testing

- Tool: pytest (dev only). Run from the project root: `python -m pytest`
- Tests live in tests/, written before the code they cover.
- Files: test_cpu, test_registers, test_memory, test_assembler, test_cache, test_programs.
- Key tests: BNE target arithmetic, 32-bit wrap, signed SLT, R0 immutable,
  misaligned/negative/out-of-range memory, missing HALT, negative PC,
  cycle limit (sum_to_n with N = 0), cache conflict (1 hit, 3 misses),
  stale-data sequence, write-through, flush, cache on/off invariant.

## Git workflow

- One branch per piece of work, merged into main when tests pass.
- Imperative commit messages. Push main after each merge.

## Timeline (sessions)

1. Skeleton, errors, Instruction, wrap32
2. RegisterFile, Memory
3. Assembler
4. CPU core (ADD ADDI SUB SLT HALT, step, run, cycle limit)
5. LW / SW via cache stub
6. BNE / J / JAL
7. Full cache and CACHE 0/1/2
8. main.py and console output
9. README and cleanup

Scope rule: nothing outside this list until phase 9 is done.
