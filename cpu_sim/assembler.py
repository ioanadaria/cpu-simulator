import re

from cpu_sim.errors import AssemblyError
from cpu_sim.instruction import Instruction

REGISTER_RE = re.compile(r"[Rr]([0-7])")
INT_RE = re.compile(r"[+-]?[0-9]+")
MEM_RE = re.compile(r"([+-]?[0-9]+)\s*\(\s*([A-Za-z0-9]+)\s*\)")

_THREE_REGS = (("rd", "reg"), ("rs", "reg"), ("rt", "reg"))

# Operands for each instruction, in source order: (field name, kind).
LAYOUTS = {
    "ADD": _THREE_REGS,
    "SUB": _THREE_REGS,
    "SLT": _THREE_REGS,
    "ADDI": (("rt", "reg"), ("rs", "reg"), ("imm", "int")),
    "BNE": (("rs", "reg"), ("rt", "reg"), ("imm", "int")),
    "J": (("imm", "int"),),
    "JAL": (("imm", "int"),),
    "LW": (("rt", "reg"), ("mem", "mem")),
    "SW": (("rt", "reg"), ("mem", "mem")),
    "CACHE": (("imm", "code"),),
    "HALT": (),
}


def parse_register(token, line_no):
    match = REGISTER_RE.fullmatch(token)
    if not match:
        raise AssemblyError(f"bad register '{token}' (use R0-R7)", line_no)
    return int(match.group(1))


def parse_int(token, line_no):
    if not INT_RE.fullmatch(token):
        raise AssemblyError(f"bad number '{token}'", line_no)
    return int(token)


def parse_mem(token, line_no):
    """Parse 'offset(Rn)' and return (offset, register_number)."""
    match = MEM_RE.fullmatch(token)
    if not match:
        raise AssemblyError(
            f"bad memory operand '{token}' (use offset(Rn), e.g. 4(R1))", line_no
        )
    return int(match.group(1)), parse_register(match.group(2), line_no)


def parse_line(text, line_no):
    """Turn one line of assembly into an Instruction, or None if it is blank."""
    code = text.split("#", 1)[0].strip()
    if not code:
        return None

    parts = code.split(None, 1)
    op = parts[0].upper()
    if op not in LAYOUTS:
        raise AssemblyError(f"unknown instruction '{parts[0]}'", line_no)

    operand_text = parts[1] if len(parts) > 1 else ""
    tokens = [t.strip() for t in operand_text.split(",")] if operand_text.strip() else []

    layout = LAYOUTS[op]
    if len(tokens) != len(layout):
        plural = "" if len(layout) == 1 else "s"
        raise AssemblyError(
            f"{op} expects {len(layout)} operand{plural}, got {len(tokens)}", line_no
        )

    fields = {}
    for (name, kind), token in zip(layout, tokens):
        if kind == "reg":
            fields[name] = parse_register(token, line_no)
        elif kind == "int":
            fields[name] = parse_int(token, line_no)
        elif kind == "mem":
            fields["imm"], fields["rs"] = parse_mem(token, line_no)
        elif kind == "code":
            value = parse_int(token, line_no)
            if value not in (0, 1, 2):
                raise AssemblyError(f"CACHE code must be 0, 1 or 2, got {value}", line_no)
            fields[name] = value

    text_out = f"{op} {', '.join(tokens)}" if tokens else op
    return Instruction(op=op, line_no=line_no, text=text_out, **fields)