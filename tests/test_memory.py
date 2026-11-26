import pytest

from cpu_sim.errors import MemoryAccessError
from cpu_sim.memory import Memory


def test_memory_starts_at_zero():
    mem = Memory()
    assert mem.read(0) == 0
    assert mem.read(1020) == 0


def test_write_then_read():
    mem = Memory()
    mem.write(4, 15)
    assert mem.read(4) == 15


def test_words_are_independent():
    mem = Memory()
    mem.write(0, 1)
    mem.write(4, 2)
    assert mem.read(0) == 1
    assert mem.read(4) == 2


def test_last_valid_address_works():
    mem = Memory()
    mem.write(1020, 7)
    assert mem.read(1020) == 7


@pytest.mark.parametrize("bad_address", [2, -4, 1021, 1024])
def test_bad_addresses_raise(bad_address):
    mem = Memory()
    with pytest.raises(MemoryAccessError):
        mem.read(bad_address)
    with pytest.raises(MemoryAccessError):
        mem.write(bad_address, 1)
    with pytest.raises(MemoryAccessError):
        mem.check_address(bad_address)


def test_negative_address_does_not_wrap_to_last_word():
    mem = Memory()
    with pytest.raises(MemoryAccessError):
        mem.write(-4, 5)
    assert mem.read(1020) == 0


def test_custom_size():
    mem = Memory(size_words=4)
    mem.write(12, 1)
    with pytest.raises(MemoryAccessError):
        mem.write(16, 1)


def test_load_initial_sets_words():
    mem = Memory()
    mem.load_initial({0: 5, 32: 9})
    assert mem.read(0) == 5
    assert mem.read(32) == 9


def test_load_initial_rejects_bad_address():
    mem = Memory()
    with pytest.raises(MemoryAccessError):
        mem.load_initial({2: 5})