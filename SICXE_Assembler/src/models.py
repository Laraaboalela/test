"""
Data models and constants for the SIC/XE Assembler.
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, List, Dict, Any


class InstructionFormat(Enum):
    FORMAT1 = 1
    FORMAT2 = 2
    FORMAT3 = 3
    FORMAT4 = 4


class AddressingMode(Enum):
    SIMPLE = auto()      # n=1, i=1
    IMMEDIATE = auto()   # n=0, i=1 (#)
    INDIRECT = auto()    # n=1, i=0 (@)


class OperandType(Enum):
    NONE = auto()
    REGISTER = auto()             # r
    TWO_REGISTERS = auto()        # r, r
    REGISTER_AND_NUM = auto()     # r, n
    NUMBER = auto()               # n (e.g. SVC)
    MEMORY = auto()               # m (standard memory operand)


# Register Name to Code mapping
REGISTER_CODES: Dict[str, int] = {
    'A': 0,
    'X': 1,
    'L': 2,
    'B': 3,
    'S': 4,
    'T': 5,
    'F': 6,
    'PC': 8,
    'SW': 9,
}


@dataclass(frozen=True)
class OpcodeEntry:
    mnemonic: str
    opcode: int
    format: InstructionFormat
    operand_type: OperandType


@dataclass
class SymbolInfo:
    name: str
    address: int
    line_defined: int
    is_relative: bool = True


@dataclass
class LiteralInfo:
    literal: str
    data_bytes: bytes
    length: int
    address: Optional[int] = None
    is_allocated: bool = False


@dataclass
class ParsedStatement:
    line_number: int
    raw_line: str
    label: Optional[str] = None
    mnemonic: Optional[str] = None
    is_extended: bool = False  # '+' prefix
    operand: Optional[str] = None
    comment: Optional[str] = None
    locctr: int = 0
    size: int = 0
    is_comment_or_empty: bool = False
    is_directive: bool = False
    generated_bytes: Optional[bytes] = None


@dataclass
class Diagnostic:
    line_number: int
    message: str
    is_error: bool = True

    def __str__(self) -> str:
        severity = "ERROR" if self.is_error else "WARNING"
        return f"Line {self.line_number}: [{severity}] {self.message}"
