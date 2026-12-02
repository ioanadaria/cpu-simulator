import pytest

from cpu_sim.assembler import parse_program_text
from cpu_sim.cache import Cache
from cpu_sim.cpu import CPU, DEFAULT_MAX_CYCLES
from cpu_sim.errors import CycleLimitError, ExecutionError
from cpu_sim.memory import Memory

# The sum_to_n program without its CACHE line (CACHE arrives in Phase 7).
SUM_TO_N = """
        LW    R1, 0(R0)
        ADDI  R2, R0, 0
loop:   ADD   R2, R2, R1
        ADDI  R1, R1, -1
        BNE   R1, R0, loop
        SW    R2, 4(R0)
        HALT
"""

LOOP_TWICE = """
        ADDI R1, R0, 2
loop:   ADDI R1, R1, -1
        BNE  R1, R0, loop
        HALT
"""


def make_cpu(source, initial=None):
    memory = Memory()
    if initial:
        memory.load_initial(initial)
    return CPU(parse_program_text(source), cache=Cache(memory)), memory


def test_bne_taken_then_not_taken():
    cpu, _ = make_cpu(LOOP_TWICE)
    results = []
    cpu.run(on_step=results.append)
    assert [r.effect for r in results] == [
        "R1 = 2", "R1 = 1", "taken -> PC 4", "R1 = 0", "not taken", "halt",
    ]
    assert cpu.cycle == 6


def test_bne_offset_is_relative_to_the_next_instruction():
    # BNE is at PC 4; offset 1 gives (4 + 4) + 1 * 4 = 12, skipping one instruction.
    cpu, _ = make_cpu("ADDI R1, R0, 1\nBNE R1, R0, 1\nADDI R2, R0, 9\nHALT")
    cpu.run()
    assert cpu.registers.read(2) == 0


def test_bne_is_not_taken_when_registers_are_equal():
    cpu, _ = make_cpu("BNE R0, R0, 5\nADDI R1, R0, 1\nHALT")
    cpu.run()
    assert cpu.registers.read(1) == 1


def test_j_skips_instructions():
    cpu, _ = make_cpu("J end\nADDI R1, R0, 9\nend: HALT")
    results = []
    cpu.run(on_step=results.append)
    assert cpu.registers.read(1) == 0
    assert results[0].effect == "jump to PC 8"
    assert cpu.cycle == 2


def test_jal_saves_the_return_address_in_r7():
    source = "ADDI R1, R0, 0\nJAL f\nADDI R2, R0, 9\nf: HALT"
    cpu, _ = make_cpu(source)
    results = []
    cpu.run(on_step=results.append)
    assert cpu.registers.read(7) == 8       # JAL is at PC 4, so PC + 4 = 8
    assert cpu.registers.read(2) == 0       # the instruction after JAL was skipped
    assert results[1].effect == "R7 = 8, jump to PC 12"


def test_sum_to_n_gives_15_for_n_5():
    cpu, memory = make_cpu(SUM_TO_N, {0: 5})
    cpu.run()
    assert memory.read(4) == 15
    assert cpu.registers.read(2) == 15
    assert cpu.cycle == 19    # LW, ADDI, 5 x (ADD, ADDI, BNE), SW, HALT


@pytest.mark.parametrize("n, expected", [(1, 1), (3, 6), (10, 55)])
def test_sum_to_n_other_values(n, expected):
    cpu, memory = make_cpu(SUM_TO_N, {0: n})
    cpu.run()
    assert memory.read(4) == expected


def test_sum_to_n_with_n_zero_stops_at_the_cycle_limit():
    cpu, memory = make_cpu(SUM_TO_N, {0: 0})
    with pytest.raises(CycleLimitError):
        cpu.run()
    assert cpu.cycle == DEFAULT_MAX_CYCLES
    assert memory.read(4) == 0     # the SW was never reached


def test_infinite_jump_loop_hits_the_cycle_limit():
    cpu, _ = make_cpu("J 0")
    with pytest.raises(CycleLimitError):
        cpu.run(max_cycles=50)
    assert cpu.cycle == 50


def test_jump_to_a_negative_index_raises_on_the_next_fetch():
    cpu, _ = make_cpu("J -1\nHALT")
    results = []
    with pytest.raises(ExecutionError):
        cpu.run(on_step=results.append)
    assert len(results) == 1       # the J itself executed


def test_branch_to_before_the_program_start_raises():
    cpu, _ = make_cpu("ADDI R1, R0, 1\nBNE R1, R0, -5\nHALT")
    with pytest.raises(ExecutionError):
        cpu.run()


def test_jump_past_the_end_raises():
    cpu, _ = make_cpu("J 5\nHALT")
    with pytest.raises(ExecutionError) as exc:
        cpu.run()
    assert "outside the program" in str(exc.value)