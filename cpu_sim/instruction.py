from dataclasses import dataclass
from typing import Optional


@dataclass
class Instruction:
    op: str
    rd: Optional[int] = None
    rs: Optional[int] = None
    rt: Optional[int] = None
    imm: Optional[int] = None   # immediate, branch offset, jump target or cache code
    line_no: int = 0            # source line, for error messages
    text: str = ""              # original text, for console output