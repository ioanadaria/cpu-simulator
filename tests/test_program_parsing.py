from pathlib import Path

import pytest

from cpu_sim.assembler import parse_program, parse_program_text
from cpu_sim.errors import AssemblyError

# Resolve programs/ relative to this file, so tests work from any directory.
PROGRAMS = Path(__file__).resolve().parent.parent / "programs"

SOURCE = """
        ADDI R1, R0, 3
loop:
        ADDI R1, R1, -1
        BNE  R1, R0, loop
        HALT
"""


def test_label_on_its_own_line():
    program = parse_program_text(SOURCE)
    assert len(program) == 4
    assert program[2].imm == -2          # loop is index 1: 1 - (2 + 1)


def test_label_on_the_same_line_as_an_instruction():
    source = "ADDI R1, R0, 2\nloop: ADDI R1, R1, -1\nBNE R1, R0, loop\nHALT"
    program = parse_program_text(source)
    assert program[2].imm == -2


def test_forward_label():
    source = "ADDI R1, R0, 1\nBNE R1, R0, done\nADDI R2, R0, 9\ndone: HALT"
    program = parse_program_text(source)
    assert program[1].imm == 1           # done is index 3: 3 - (1 + 1)


@pytest.mark.parametrize("op", ["J", "JAL"])
def test_jump_labels_are_absolute_indexes(op):
    program = parse_program_text(f"{op} end\nADDI R1, R0, 1\nend: HALT")
    assert program[0].imm == 2


def test_numeric_targets_pass_through():
    program = parse_program_text("BNE R1, R0, -3\nHALT")
    assert program[0].imm == -3


def test_two_labels_on_the_same_instruction():
    program = parse_program_text("J b\na:\nb: HALT")
    assert len(program) == 2
    assert program[0].imm == 1


def test_line_numbers_and_text_survive_labels_and_blank_lines():
    program = parse_program_text(SOURCE)
    assert [i.line_no for i in program] == [2, 4, 5, 6]
    assert program[2].text == "BNE R1, R0, loop"


@pytest.mark.parametrize(
    "source, fragment, line",
    [
        ("BNE R1, R0, nowhere\nHALT", "undefined label 'nowhere'", 1),
        ("a: HALT\na: HALT", "duplicate label 'a'", 2),
        ("1loop: HALT", "bad label name", 1),
        ("HALT\nend:", "no instruction after it", 2),
        ("Loop: HALT\nJ loop", "undefined label 'loop'", 2),
        ("\n\nloop:\nFOO R1", "FOO", 4),
        ("x: ADD R1, R2", "expects 3", 1),
        ("J 1x\nHALT", "bad target '1x'", 1),
    ],
)
def test_bad_programs_report_the_right_line(source, fragment, line):
    with pytest.raises(AssemblyError) as exc:
        parse_program_text(source)
    assert f"line {line}" in str(exc.value)
    assert fragment in str(exc.value)


def test_program_with_no_instructions_is_an_error():
    with pytest.raises(AssemblyError) as exc:
        parse_program_text("# nothing here\n\n")
    assert "no instructions" in str(exc.value)


@pytest.mark.parametrize("name, count", [("sum_to_n.asm", 8), ("cache_test.asm", 6)])
def test_example_programs_parse(name, count):
    program = parse_program(PROGRAMS / name)
    assert len(program) == count
    assert program[-1].op == "HALT"


def test_sum_to_n_loop_branch():
    bne = parse_program(PROGRAMS / "sum_to_n.asm")[5]
    assert bne.op == "BNE"
    assert bne.imm == -3


def test_missing_file_raises_assembly_error():
    with pytest.raises(AssemblyError) as exc:
        parse_program("does_not_exist.asm")
    assert "does_not_exist.asm" in str(exc.value)