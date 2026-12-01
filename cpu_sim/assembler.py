import re

from cpu_sim.cpu import wrap32
from cpu_sim.errors import AssemblyError
from cpu_sim.instruction import Instruction

REGISTER_RE = re.compile(r"[Rr]([0-7])")
INT_RE = re.compile(r"[+-]?[0-9]+")
MEM_RE = re.compile(r"([+-]?[0-9]+)\s*\(\s*([A-Za-z0-9]+)\s*\)")
LABEL_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
LABEL_START_RE = re.compile(r"([^\s:]+)\s*:")
NUMBER_RE = re.compile(r"[+-]?(?:0[xX][0-9a-fA-F]+|[0-9]+)")

_THREE_REGS = (("rd", "reg"), ("rs", "reg"), ("rt", "reg"))

# Operands for each instruction, in source order: (field name, kind).
LAYOUTS = {
    "ADD": _THREE_REGS,
    "SUB": _THREE_REGS,
    "SLT": _THREE_REGS,
    "ADDI": (("rt", "reg"), ("rs", "reg"), ("imm", "int")),
    "BNE": (("rs", "reg"), ("rt", "reg"), ("imm", "branch")),
    "J": (("imm", "jump"),),
    "JAL": (("imm", "jump"),),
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


def parse_target(token, line_no, labels, index, relative):
    """A number passes through; a label is looked up.

    relative=True  (BNE): offset from the next instruction.
    relative=False (J/JAL): absolute instruction index.
    """
    if INT_RE.fullmatch(token):
        return int(token)
    if not LABEL_RE.fullmatch(token):
        raise AssemblyError(f"bad target '{token}' (use a number or a label)", line_no)
    if token not in labels:
        raise AssemblyError(f"undefined label '{token}'", line_no)
    target = labels[token]
    return target - (index + 1) if relative else target


def parse_line(text, line_no, labels=None, index=0):
    """Turn one line of assembly (with no label) into an Instruction.

    Returns None for a blank or comment-only line. `labels` maps label name to
    instruction index; `index` is this instruction's own index (used by BNE).
    """
    if labels is None:
        labels = {}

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
        elif kind == "branch":
            fields[name] = parse_target(token, line_no, labels, index, relative=True)
        elif kind == "jump":
            fields[name] = parse_target(token, line_no, labels, index, relative=False)
        elif kind == "code":
            value = parse_int(token, line_no)
            if value not in (0, 1, 2):
                raise AssemblyError(f"CACHE code must be 0, 1 or 2, got {value}", line_no)
            fields[name] = value

    text_out = f"{op} {', '.join(tokens)}" if tokens else op
    return Instruction(op=op, line_no=line_no, text=text_out, **fields)


def _assemble(lines):
    labels = {}    # name -> (instruction index, line number)
    pending = []   # (line number, code) for every instruction line

    # Pass 1: collect labels and instruction lines.
    for line_no, raw in enumerate(lines, start=1):
        code = raw.split("#", 1)[0].strip()
        while True:
            match = LABEL_START_RE.match(code)
            if not match:
                break
            name = match.group(1)
            if not LABEL_RE.fullmatch(name):
                raise AssemblyError(
                    f"bad label name '{name}' "
                    "(letters, digits and _ only; cannot start with a digit)",
                    line_no,
                )
            if name in labels:
                raise AssemblyError(
                    f"duplicate label '{name}' (first defined on line {labels[name][1]})",
                    line_no,
                )
            labels[name] = (len(pending), line_no)
            code = code[match.end():].strip()
        if code:
            pending.append((line_no, code))

    if not pending:
        raise AssemblyError("program contains no instructions")

    for name, (index, line_no) in labels.items():
        if index >= len(pending):
            raise AssemblyError(f"label '{name}' has no instruction after it", line_no)

    label_index = {name: index for name, (index, _) in labels.items()}

    # Pass 2: parse every instruction, resolving labels.
    return [
        parse_line(code, line_no, label_index, i)
        for i, (line_no, code) in enumerate(pending)
    ]


def _read_text(path):
    try:
        # utf-8-sig also strips the invisible BOM some Windows editors add.
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except OSError as exc:
        raise AssemblyError(f"cannot open '{path}': {exc.strerror}") from exc


def parse_program_text(source):
    """Assemble a whole program from a string. Returns a list of Instruction."""
    return _assemble(source.splitlines())


def parse_program(path):
    """Assemble a whole program from a file."""
    return parse_program_text(_read_text(path))


def parse_number(token, line_no, what):
    if not NUMBER_RE.fullmatch(token):
        raise AssemblyError(f"bad {what} '{token}' (use decimal or 0x hex)", line_no)
    return int(token, 16) if "x" in token.lower() else int(token)


def parse_memory_text(source):
    """Parse 'address value' lines. Returns {byte_address: signed 32-bit value}."""
    values = {}
    first_seen = {}
    for line_no, raw in enumerate(source.splitlines(), start=1):
        code = raw.split("#", 1)[0].strip()
        if not code:
            continue
        parts = code.split()
        if len(parts) != 2:
            raise AssemblyError(f"expected 'address value', got '{code}'", line_no)
        addr = parse_number(parts[0], line_no, "address")
        value = parse_number(parts[1], line_no, "value")
        if not -(2**31) <= value <= 2**32 - 1:
            raise AssemblyError(f"value {value} does not fit in 32 bits", line_no)
        if addr in values:
            raise AssemblyError(
                f"address {addr} is listed twice (first on line {first_seen[addr]})",
                line_no,
            )
        values[addr] = wrap32(value)
        first_seen[addr] = line_no
    return values


def parse_memory_file(path):
    """Parse a memory init file. Returns {byte_address: value}."""
    return parse_memory_text(_read_text(path))