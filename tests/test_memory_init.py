from pathlib import Path

import pytest

from cpu_sim.assembler import parse_memory_file, parse_memory_text
from cpu_sim.errors import AssemblyError

PROGRAMS = Path(__file__).resolve().parent.parent / "programs"


def test_basic_pairs():
    assert parse_memory_text("# address value\n0 5\n32 9\n") == {0: 5, 32: 9}


def test_hex_addresses_and_values():
    assert parse_memory_text("4 0x10\n0x10 0x1F") == {4: 16, 16: 31}


def test_negative_decimal_value():
    assert parse_memory_text("0 -7") == {0: -7}


def test_comments_and_blank_lines_are_ignored():
    assert parse_memory_text("\n# header\n0 5   # five\n\n") == {0: 5}


def test_empty_source_gives_empty_dict():
    assert parse_memory_text("") == {}


def test_32_bit_boundaries():
    source = "0 2147483647\n4 -2147483648\n8 4294967295"
    assert parse_memory_text(source) == {0: 2147483647, 4: -2147483648, 8: -1}


@pytest.mark.parametrize(
    "source, fragment, line",
    [
        ("0", "expected", 1),
        ("0 1 2", "expected", 1),
        ("abc 5", "abc", 1),
        ("0 five", "five", 1),
        ("0 4294967296", "32 bits", 1),
        ("0 -2147483649", "32 bits", 1),
        ("# c\n0 5\n0 6", "twice", 3),
    ],
)
def test_bad_memory_files_report_the_right_line(source, fragment, line):
    with pytest.raises(AssemblyError) as exc:
        parse_memory_text(source)
    assert f"line {line}" in str(exc.value)
    assert fragment in str(exc.value)


def test_example_memory_files_parse():
    assert parse_memory_file(PROGRAMS / "sum_to_n_mem.txt") == {0: 5}
    assert parse_memory_file(PROGRAMS / "cache_test_mem.txt") == {0: 7, 32: 9}


def test_missing_memory_file_raises_assembly_error():
    with pytest.raises(AssemblyError) as exc:
        parse_memory_file("does_not_exist.txt")
    assert "does_not_exist.txt" in str(exc.value)