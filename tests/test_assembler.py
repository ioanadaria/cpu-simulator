import pytest

from cpu_sim.assembler import parse_line
from cpu_sim.errors import AssemblyError
from cpu_sim.instruction import Instruction


@pytest.mark.parametrize("text", ["", "   ", "# just a comment", "   # indented comment"])
def test_blank_and_comment_lines_return_none(text):
    assert parse_line(text, 1) is None


@pytest.mark.parametrize("op", ["ADD", "SUB", "SLT"])
def test_three_register_instructions(op):
    expected = Instruction(op=op, rd=1, rs=2, rt=3, line_no=5, text=f"{op} R1, R2, R3")
    assert parse_line(f"{op} R1, R2, R3", 5) == expected


def test_addi_with_negative_immediate():
    expected = Instruction(op="ADDI", rt=1, rs=0, imm=-5, line_no=2, text="ADDI R1, R0, -5")
    assert parse_line("ADDI R1, R0, -5", 2) == expected


def test_lw():
    expected = Instruction(op="LW", rt=1, rs=2, imm=4, line_no=3, text="LW R1, 4(R2)")
    assert parse_line("LW R1, 4(R2)", 3) == expected


def test_sw_with_negative_offset():
    expected = Instruction(op="SW", rt=3, rs=0, imm=-8, line_no=4, text="SW R3, -8(R0)")
    assert parse_line("SW R3, -8(R0)", 4) == expected


def test_bne_numeric_offset():
    expected = Instruction(op="BNE", rs=1, rt=0, imm=-3, line_no=6, text="BNE R1, R0, -3")
    assert parse_line("BNE R1, R0, -3", 6) == expected


@pytest.mark.parametrize("op", ["J", "JAL"])
def test_jumps(op):
    expected = Instruction(op=op, imm=4, line_no=7, text=f"{op} 4")
    assert parse_line(f"{op} 4", 7) == expected


@pytest.mark.parametrize("code", [0, 1, 2])
def test_cache_codes(code):
    expected = Instruction(op="CACHE", imm=code, line_no=8, text=f"CACHE {code}")
    assert parse_line(f"CACHE {code}", 8) == expected


def test_halt():
    expected = Instruction(op="HALT", line_no=9, text="HALT")
    assert parse_line("HALT", 9) == expected


def test_case_spacing_and_comments_are_handled():
    instr = parse_line("   add r1,r2,R3    # add them", 12)
    assert (instr.op, instr.rd, instr.rs, instr.rt) == ("ADD", 1, 2, 3)
    assert instr.line_no == 12


@pytest.mark.parametrize(
    "text, fragment",
    [
        ("ADDD R1, R1, R1", "ADDD"),
        ("ADD R1, R2", "expects 3"),
        ("ADD R1, R2, R3,", "expects 3"),
        ("ADD R1, R2, R8", "R8"),
        ("ADDI R1, R0, abc", "abc"),
        ("ADDI R1, R0, 1_0", "1_0"),
        ("LW R1, R2", "R2"),
        ("LW R1, 4(R9)", "R9"),
        ("CACHE 3", "0, 1 or 2"),
        ("HALT R1", "expects 0"),
        ("J", "expects 1"),
    ],
)
def test_bad_lines_raise_with_line_number(text, fragment):
    with pytest.raises(AssemblyError) as exc:
        parse_line(text, 7)
    assert "line 7" in str(exc.value)
    assert fragment in str(exc.value)