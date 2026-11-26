import pytest

from cpu_sim.registers import RegisterFile


def test_all_registers_start_at_zero():
    regs = RegisterFile()
    assert regs.dump() == [0] * 8


def test_write_then_read():
    regs = RegisterFile()
    regs.write(3, 42)
    assert regs.read(3) == 42


def test_r0_ignores_writes():
    regs = RegisterFile()
    regs.write(0, 99)
    assert regs.read(0) == 0


def test_r7_is_writable():
    regs = RegisterFile()
    regs.write(7, -1)
    assert regs.read(7) == -1


@pytest.mark.parametrize("bad_index", [-1, 8, 100])
def test_invalid_index_raises(bad_index):
    regs = RegisterFile()
    with pytest.raises(ValueError):
        regs.read(bad_index)
    with pytest.raises(ValueError):
        regs.write(bad_index, 1)


def test_dump_returns_a_copy():
    regs = RegisterFile()
    snapshot = regs.dump()
    snapshot[1] = 123
    assert regs.read(1) == 0