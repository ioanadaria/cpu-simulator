NUM_REGISTERS = 8


class RegisterFile:
    """Eight registers, R0-R7. R0 is hardwired to 0."""

    def __init__(self):
        self._regs = [0] * NUM_REGISTERS

    def _check_index(self, index):
        if not 0 <= index < NUM_REGISTERS:
            raise ValueError(
                f"register R{index} does not exist (valid: R0-R{NUM_REGISTERS - 1})"
            )

    def read(self, index):
        self._check_index(index)
        return self._regs[index]

    def write(self, index, value):
        self._check_index(index)
        if index == 0:
            return  # R0 is hardwired to 0, so writes are ignored
        self._regs[index] = value

    def dump(self):
        """Return a copy of all register values, for the final summary."""
        return list(self._regs)