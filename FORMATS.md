# File Formats

## Program file (.asm)

- One instruction per line. `#` starts a comment. Blank lines are ignored.
- Mnemonics and registers are case-insensitive. Registers are R0-R7.
- Operands are separated by commas. Immediates are decimal and may be negative.
- Labels: `name:` on its own line or before an instruction. Letters, digits and
  underscore only. Duplicate or undefined labels are errors.
- BNE offset: if a label is used, offset = label_index - (BNE_index + 1).
- J / JAL: a label or an instruction index.

| Instruction | Syntax |
| --- | --- |
| ADD, SUB, SLT | `ADD Rd, Rs, Rt` |
| ADDI | `ADDI Rt, Rs, immd` |
| BNE | `BNE Rs, Rt, label_or_offset` |
| J, JAL | `J label_or_index` |
| LW, SW | `LW Rt, offset(Rs)` |
| CACHE | `CACHE code` (0 = off, 1 = on, 2 = flush) |
| HALT | `HALT` |

## Memory init file (.txt)

- One `address value` pair per line. `#` starts a comment.
- Address: byte address, multiple of 4, within data memory.
- Value: decimal or hex (`0x...`). Unlisted addresses start at 0.

## Console output

1. Loaded-file summary
2. One line per executed instruction: cycle, PC, instruction, effect
3. Final summary: halt reason, registers, non-zero memory, cache hits/misses
4. Errors: `Error (line N): message`, then exit

## Additions (assembler)

- Labels are case-sensitive, cannot start with a digit, and must be followed
  (on the same line or a later one) by an instruction.
- A program with no instructions is an error. Numeric J/JAL/BNE targets are not
  range-checked at assembly time; the CPU's fetch check catches them.
- Memory init: addresses and values may be decimal or 0x hex. Values from
  -2147483648 to 4294967295 are accepted (0xFFFFFFFF is stored as -1); anything
  larger is an error. An address listed twice is an error.
