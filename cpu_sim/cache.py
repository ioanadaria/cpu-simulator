class Cache:
    """Phase 5 stub: forwards every access to Memory.

    Phase 7 adds the real cache behind this same interface.
    """

    def __init__(self, memory):
        self.memory = memory
        self.last_access = "bypass"

    def read(self, addr):
        self.last_access = "bypass"
        return self.memory.read(addr)

    def write(self, addr, value):
        self.last_access = "bypass"
        self.memory.write(addr, value)