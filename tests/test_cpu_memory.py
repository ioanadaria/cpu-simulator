import pytest

from cpu_sim.assembler import parse_program_text
from cpu_sim.cache import Cache
from cpu_sim.cpu import CPU
from cpu_sim.errors import MemoryAccessError
from cpu_sim.memory import Memory


def make_cpu(source, initial=None):
    memory = Memory()
    if initial:
        memory.load_initial(initial)
    return CPU(parse_program_text(source), cache=Cache(memory)), memory


def test_lw_reads_initial_memory():
    cpu, _ = make_cpu("LW R1, 0(R0)\nHALT", {0: 5})
    cpu.run()
    assert cpu.registers.read(1) == 5


def test_sw_writes_memory():
    cpu, memory = make_cpu("ADDI R1, R0, 15\nSW R1, 4(R0)\nHALT")
    cpu.run()
    assert memory.read(4) == 15


def test_sw_then_lw_round_trip():
    cpu, _ = make_cpu("ADDI R1, R0, 42\nSW R1, 8(R0)\nLW R2, 8(R0)\nHALT")
    cpu.run()
    assert cpu.registers.read(2) == 42


def test_address_is_base_register_plus_offset():
    cpu, _ = make_cpu("ADDI R1, R0, 8\nLW R2, 4(R1)\nHALT", {12: 7})
    cpu.run()
    assert cpu.registers.read(2) == 7


def test_negative_offset():
    cpu, _ = make_cpu("ADDI R1, R0, 8\nLW R2, -4(R1)\nHALT", {4: 9})
    cpu.run()
    assert cpu.registers.read(2) == 9


def test_lw_into_r0_is_ignored():
    cpu, _ = make_cpu("LW R0, 0(R0)\nHALT", {0: 5})
    cpu.run()
    assert cpu.registers.read(0) == 0


def test_effect_text():
    cpu, _ = make_cpu("ADDI R1, R0, 15\nSW R1, 4(R0)\nLW R2, 4(R0)\nHALT")
    results = []
    cpu.run(on_step=results.append)
    assert results[1].effect == "mem[4] = 15"
    assert results[2].effect == "R2 = 15"


def test_negative_value_survives_a_round_trip():
    cpu, _ = make_cpu("ADDI R1, R0, -1\nSW R1, 0(R0)\nLW R2, 0(R0)\nHALT")
    cpu.run()
    assert cpu.registers.read(2) == -1


@pytest.mark.parametrize(
    "instruction",
    ["LW R1, 2(R0)", "LW R1, -4(R0)", "SW R1, 1024(R0)", "LW R1, 4294967300(R0)"],
)
def test_bad_addresses_raise_and_do_not_count_as_a_cycle(instruction):
    cpu, _ = make_cpu(f"{instruction}\nHALT")
    with pytest.raises(MemoryAccessError) as exc:
        cpu.run()
    assert "line 1" in str(exc.value)
    assert cpu.cycle == 0
    assert cpu.pc == 0


def test_failed_sw_leaves_memory_unchanged():
    cpu, memory = make_cpu("ADDI R1, R0, 5\nSW R1, 2(R0)\nHALT")
    with pytest.raises(MemoryAccessError):
        cpu.run()
    assert all(memory.read(a) == 0 for a in range(0, 1024, 4))


def test_error_message_names_the_line_and_instruction():
    cpu, _ = make_cpu("ADDI R1, R0, 1\nLW R2, 2(R0)\nHALT")
    with pytest.raises(MemoryAccessError) as exc:
        cpu.run()
    assert "line 2" in str(exc.value)
    assert "LW R2, 2(R0)" in str(exc.value)


def test_cpu_creates_its_own_memory_by_default():
    cpu = CPU(parse_program_text("ADDI R1, R0, 3\nSW R1, 0(R0)\nLW R2, 0(R0)\nHALT"))
    cpu.run()
    assert cpu.registers.read(2) == 3