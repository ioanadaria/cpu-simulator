import pytest

from cpu_sim.assembler import parse_program_text
from cpu_sim.cpu import CPU, StepResult
from cpu_sim.errors import CycleLimitError, ExecutionError


def make_cpu(source):
    return CPU(parse_program_text(source))


def run_to_halt(source):
    cpu = make_cpu(source)
    cpu.run()
    return cpu


def test_add():
    cpu = run_to_halt("ADDI R1, R0, 5\nADDI R2, R0, 7\nADD R3, R1, R2\nHALT")
    assert cpu.registers.read(3) == 12


def test_sub():
    cpu = run_to_halt("ADDI R1, R0, 5\nADDI R2, R0, 7\nSUB R3, R1, R2\nHALT")
    assert cpu.registers.read(3) == -2


def test_slt_true_and_false():
    source = "ADDI R1, R0, 3\nADDI R2, R0, 5\nSLT R3, R1, R2\nSLT R4, R2, R1\nHALT"
    cpu = run_to_halt(source)
    assert cpu.registers.read(3) == 1
    assert cpu.registers.read(4) == 0


def test_slt_is_signed():
    source = "ADDI R1, R0, -1\nADDI R2, R0, 1\nSLT R3, R1, R2\nHALT"
    assert run_to_halt(source).registers.read(3) == 1


def test_addi_overflow_wraps():
    source = "ADDI R1, R0, 2147483647\nADDI R1, R1, 1\nHALT"
    assert run_to_halt(source).registers.read(1) == -2147483648


def test_add_overflow_wraps():
    source = "ADDI R1, R0, 2147483647\nADD R2, R1, R1\nHALT"
    assert run_to_halt(source).registers.read(2) == -2


def test_sub_underflow_wraps():
    source = "ADDI R1, R0, -2147483648\nADDI R2, R0, 1\nSUB R3, R1, R2\nHALT"
    assert run_to_halt(source).registers.read(3) == 2147483647


def test_write_to_r0_is_ignored_and_reported():
    cpu = make_cpu("ADDI R0, R0, 5\nHALT")
    results = []
    cpu.run(on_step=results.append)
    assert cpu.registers.read(0) == 0
    assert results[0].effect.startswith("R0 unchanged")


def test_destination_can_also_be_a_source():
    cpu = run_to_halt("ADDI R1, R0, 4\nADD R1, R1, R1\nHALT")
    assert cpu.registers.read(1) == 8


def test_halt_stops_the_cpu_and_leaves_pc_on_the_halt():
    cpu = run_to_halt("ADDI R1, R0, 1\nHALT")
    assert cpu.halted
    assert cpu.pc == 4
    assert cpu.cycle == 2


def test_step_results_describe_each_instruction():
    cpu = make_cpu("ADDI R1, R0, 5\nHALT")
    results = []
    cpu.run(on_step=results.append)
    assert results == [
        StepResult(cycle=1, pc=0, text="ADDI R1, R0, 5", effect="R1 = 5"),
        StepResult(cycle=2, pc=4, text="HALT", effect="halt"),
    ]


def test_step_advances_pc_by_4():
    cpu = make_cpu("ADDI R1, R0, 1\nHALT")
    cpu.step()
    assert cpu.pc == 4
    assert cpu.cycle == 1


def test_step_after_halt_raises():
    cpu = run_to_halt("HALT")
    with pytest.raises(ExecutionError):
        cpu.step()


def test_missing_halt_raises_after_running_the_last_instruction():
    cpu = make_cpu("ADDI R1, R0, 1")
    results = []
    with pytest.raises(ExecutionError) as exc:
        cpu.run(on_step=results.append)
    assert "missing HALT" in str(exc.value)
    assert len(results) == 1


def test_negative_pc_raises_instead_of_wrapping_to_the_last_instruction():
    cpu = make_cpu("ADDI R1, R0, 9\nHALT")
    cpu.pc = -4
    with pytest.raises(ExecutionError):
        cpu.step()
    assert not cpu.halted


def test_misaligned_pc_raises():
    cpu = make_cpu("ADDI R1, R0, 9\nHALT")
    cpu.pc = 2
    with pytest.raises(ExecutionError):
        cpu.step()


def test_cycle_limit_raises():
    cpu = make_cpu("ADDI R1, R0, 1\nADDI R2, R0, 2\nHALT")
    with pytest.raises(CycleLimitError):
        cpu.run(max_cycles=2)
    assert cpu.cycle == 2


def test_program_may_halt_on_the_last_allowed_cycle():
    cpu = make_cpu("ADDI R1, R0, 1\nADDI R2, R0, 2\nHALT")
    cpu.run(max_cycles=3)
    assert cpu.halted
    assert cpu.cycle == 3


def test_empty_program_raises():
    with pytest.raises(ExecutionError):
        CPU([]).step()