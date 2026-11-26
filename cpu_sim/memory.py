from cpu_sim.errors import MemoryAccessError

WORD_BYTES = 4


class Memory:
    """Word storage addressed by byte addresses that must be multiples of 4."""

    def __init__(self, size_words=256):
        self.size_words = size_words
        self._words = [0] * size_words

    def check_address(self, addr):
        size_bytes = self.size_words * WORD_BYTES
        if addr < 0 or addr >= size_bytes:
            raise MemoryAccessError(
                f"address {addr} is outside memory (0 to {size_bytes - WORD_BYTES})"
            )
        if addr % WORD_BYTES != 0:
            raise MemoryAccessError(f"address {addr} is not a multiple of {WORD_BYTES}")

    def read(self, addr):
        self.check_address(addr)
        return self._words[addr // WORD_BYTES]

    def write(self, addr, value):
        self.check_address(addr)
        self._words[addr // WORD_BYTES] = value

    def load_initial(self, values):
        """values: a dict of {byte_address: value}."""
        for addr, value in values.items():
            self.write(addr, value)