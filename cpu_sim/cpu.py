from dataclasses import dataclass

from cpu_sim.cache import Cache
from cpu_sim.errors import CycleLimitError, ExecutionError, MemoryAccessError
from cpu_sim.memory import Memory
from cpu_sim.registers import RegisterFile

DEFAULT_MAX_CYCLES = 10_000


def wrap32(x):
    """Wrap an integer into the signed 32-bit range."""
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x >= 0x80000000 else x


@dataclass
class StepResult:
    """What one executed instruction did. main.py turns this into console output."""

    cycle: int
    pc: int      # PC of the instruction, before it ran
    text: str
    effect: str


class CPU:
    def __init__(self, program, registers=None, cache=None):
        self.program = program
        self.registers = registers if registers is not None else RegisterFile()
        self.cache = cache if cache is not None else Cache(Memory())
        self.pc = 0
        self.cycle = 0
        self.halted = False
        self._next_pc = 0
        self._handlers = {
            "ADD": self._add,
            "SUB": self._sub,
            "SLT": self._slt,
            "ADDI": self._addi,
            "LW": self._lw,
            "SW": self._sw,
            "BNE": self._bne,
            "J": self._j,
            "JAL": self._jal,
            "HALT": self._halt,
        }

    def step(self):
        """Fetch, decode and execute one instruction. Returns a StepResult."""
        if self.halted:
            raise ExecutionError("cannot step: the CPU has already halted")

        # Fetch
        index = self.pc // 4
        if self.pc % 4 != 0 or not 0 <= index < len(self.program):
            raise ExecutionError(f"PC {self.pc} is outside the program (missing HALT?)")
        instr = self.program[index]

        # Decode
        handler = self._handlers.get(instr.op)
        if handler is None:
            raise ExecutionError(f"instruction '{instr.op}' is not supported yet")

        # Execute
        self._next_pc = self.pc + 4
        try:
            effect = handler(instr)
        except MemoryAccessError as exc:
            raise MemoryAccessError(f"line {instr.line_no}: {instr.text}: {exc}") from exc

        # Commit
        self.cycle += 1
        result = StepResult(self.cycle, self.pc, instr.text, effect)
        if not self.halted:
            self.pc = self._next_pc
        return result

    def run(self, max_cycles=DEFAULT_MAX_CYCLES, on_step=None):
        """Run until HALT. on_step(result) is called after every instruction."""
        while not self.halted:
            if self.cycle >= max_cycles:
                raise CycleLimitError(
                    f"stopped after {max_cycles} cycles without reaching HALT"
                )
            result = self.step()
            if on_step is not None:
                on_step(result)

    # ---- helpers -------------------------------------------------------

    def _write(self, index, value):
        """Write a register and return the effect text. R0 ignores writes."""
        if index == 0:
            return "R0 unchanged (R0 is always 0)"
        self.registers.write(index, value)
        return f"R{index} = {value}"

    def _address(self, i):
        """Rs + offset. Deliberately not wrapped, so out-of-range can't alias."""
        return self.registers.read(i.rs) + i.imm

    # ---- instruction handlers -----------------------------------------

    def _add(self, i):
        value = wrap32(self.registers.read(i.rs) + self.registers.read(i.rt))
        return self._write(i.rd, value)

    def _sub(self, i):
        value = wrap32(self.registers.read(i.rs) - self.registers.read(i.rt))
        return self._write(i.rd, value)

    def _slt(self, i):
        less = self.registers.read(i.rs) < self.registers.read(i.rt)
        return self._write(i.rd, 1 if less else 0)

    def _addi(self, i):
        value = wrap32(self.registers.read(i.rs) + i.imm)
        return self._write(i.rt, value)

    def _lw(self, i):
        value = self.cache.read(self._address(i))
        return self._write(i.rt, value)

    def _sw(self, i):
        addr = self._address(i)
        value = self.registers.read(i.rt)
        self.cache.write(addr, value)
        return f"mem[{addr}] = {value}"

    def _bne(self, i):
        if self.registers.read(i.rs) == self.registers.read(i.rt):
            return "not taken"
        self._next_pc = (self.pc + 4) + i.imm * 4
        return f"taken -> PC {self._next_pc}"

    def _j(self, i):
        self._next_pc = i.imm * 4
        return f"jump to PC {self._next_pc}"

    def _jal(self, i):
        link = self._write(7, self.pc + 4)
        self._next_pc = i.imm * 4
        return f"{link}, jump to PC {self._next_pc}"

    def _halt(self, i):
        self.halted = True
        return "halt"