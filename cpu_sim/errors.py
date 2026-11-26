class SimulatorError(Exception):
    """Base class for every error the simulator raises on purpose."""


class AssemblyError(SimulatorError):
    """Bad input file. Message includes the line number when known."""

    def __init__(self, message, line_no=None):
        self.message = message
        self.line_no = line_no
        prefix = f"Error (line {line_no}): " if line_no is not None else "Error: "
        super().__init__(prefix + message)


class MemoryAccessError(SimulatorError):
    """Misaligned, negative or out-of-range memory address."""


class CycleLimitError(SimulatorError):
    """Program ran for the maximum number of cycles without halting."""


class ExecutionError(SimulatorError):
    """The PC points outside the program (for example, a missing HALT)."""