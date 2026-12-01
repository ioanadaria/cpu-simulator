import pytest

from cpu_sim.cache import Cache
from cpu_sim.errors import MemoryAccessError
from cpu_sim.memory import Memory


def test_read_is_forwarded_to_memory():
    memory = Memory()
    memory.write(4, 11)
    assert Cache(memory).read(4) == 11


def test_write_is_forwarded_to_memory():
    memory = Memory()
    Cache(memory).write(8, 3)
    assert memory.read(8) == 3


def test_bad_address_raises_from_memory():
    cache = Cache(Memory())
    with pytest.raises(MemoryAccessError):
        cache.read(2)
    with pytest.raises(MemoryAccessError):
        cache.write(-4, 1)


def test_last_access_is_bypass():
    cache = Cache(Memory())
    cache.read(0)
    assert cache.last_access == "bypass"