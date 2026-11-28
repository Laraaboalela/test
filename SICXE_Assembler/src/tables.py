"""
Opcode table (OPTAB), Symbol table (SYMTAB), and Literal table (LITTAB) management.
"""

from typing import Dict, Optional, List, Set
from .models import (
    InstructionFormat,
    OperandType,
    OpcodeEntry,
    SymbolInfo,
    LiteralInfo,
    REGISTER_CODES,
    Diagnostic,
)

# Instruction Operation Code Table (OPTAB)
OPTAB: Dict[str, OpcodeEntry] = {
    # Format 1
    "FIX": OpcodeEntry("FIX", 0xC4, InstructionFormat.FORMAT1, OperandType.NONE),
    "FLOAT": OpcodeEntry("FLOAT", 0xC0, InstructionFormat.FORMAT1, OperandType.NONE),
    "HIO": OpcodeEntry("HIO", 0xF4, InstructionFormat.FORMAT1, OperandType.NONE),
    "NORM": OpcodeEntry("NORM", 0xC8, InstructionFormat.FORMAT1, OperandType.NONE),
    "SIO": OpcodeEntry("SIO", 0xF0, InstructionFormat.FORMAT1, OperandType.NONE),
    "TIO": OpcodeEntry("TIO", 0xF8, InstructionFormat.FORMAT1, OperandType.NONE),

    # Format 2
    "CLEAR": OpcodeEntry("CLEAR", 0xB4, InstructionFormat.FORMAT2, OperandType.REGISTER),
    "TIXR": OpcodeEntry("TIXR", 0xB8, InstructionFormat.FORMAT2, OperandType.REGISTER),
    "ADDR": OpcodeEntry("ADDR", 0x90, InstructionFormat.FORMAT2, OperandType.TWO_REGISTERS),
    "COMPR": OpcodeEntry("COMPR", 0xA0, InstructionFormat.FORMAT2, OperandType.TWO_REGISTERS),
    "DIVR": OpcodeEntry("DIVR", 0x9C, InstructionFormat.FORMAT2, OperandType.TWO_REGISTERS),
    "MULR": OpcodeEntry("MULR", 0x98, InstructionFormat.FORMAT2, OperandType.TWO_REGISTERS),
    "RMO": OpcodeEntry("RMO", 0xAC, InstructionFormat.FORMAT2, OperandType.TWO_REGISTERS),
    "SUBR": OpcodeEntry("SUBR", 0x94, InstructionFormat.FORMAT2, OperandType.TWO_REGISTERS),
    "SHIFTL": OpcodeEntry("SHIFTL", 0xA4, InstructionFormat.FORMAT2, OperandType.REGISTER_AND_NUM),
    "SHIFTR": OpcodeEntry("SHIFTR", 0xA8, InstructionFormat.FORMAT2, OperandType.REGISTER_AND_NUM),
    "SVC": OpcodeEntry("SVC", 0xB0, InstructionFormat.FORMAT2, OperandType.NUMBER),

    # Format 3/4
    "ADD": OpcodeEntry("ADD", 0x18, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "ADDF": OpcodeEntry("ADDF", 0x58, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "AND": OpcodeEntry("AND", 0x40, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "COMP": OpcodeEntry("COMP", 0x28, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "COMPF": OpcodeEntry("COMPF", 0x88, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "DIV": OpcodeEntry("DIV", 0x24, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "DIVF": OpcodeEntry("DIVF", 0x64, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "J": OpcodeEntry("J", 0x3C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "JEQ": OpcodeEntry("JEQ", 0x30, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "JGT": OpcodeEntry("JGT", 0x34, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "JLT": OpcodeEntry("JLT", 0x38, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "JSUB": OpcodeEntry("JSUB", 0x48, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDA": OpcodeEntry("LDA", 0x00, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDB": OpcodeEntry("LDB", 0x68, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDCH": OpcodeEntry("LDCH", 0x50, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDF": OpcodeEntry("LDF", 0x70, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDL": OpcodeEntry("LDL", 0x08, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDS": OpcodeEntry("LDS", 0x6C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDT": OpcodeEntry("LDT", 0x74, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LDX": OpcodeEntry("LDX", 0x04, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "LPS": OpcodeEntry("LPS", 0xD0, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "MUL": OpcodeEntry("MUL", 0x20, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "MULF": OpcodeEntry("MULF", 0x60, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "OR": OpcodeEntry("OR", 0x44, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "RD": OpcodeEntry("RD", 0xD8, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "RSUB": OpcodeEntry("RSUB", 0x4C, InstructionFormat.FORMAT3, OperandType.NONE),
    "SSK": OpcodeEntry("SSK", 0xEC, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STA": OpcodeEntry("STA", 0x0C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STB": OpcodeEntry("STB", 0x78, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STCH": OpcodeEntry("STCH", 0x54, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STF": OpcodeEntry("STF", 0x80, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STI": OpcodeEntry("STI", 0xD4, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STL": OpcodeEntry("STL", 0x14, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STS": OpcodeEntry("STS", 0x7C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STSW": OpcodeEntry("STSW", 0xE8, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STT": OpcodeEntry("STT", 0x84, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "STX": OpcodeEntry("STX", 0x10, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "SUB": OpcodeEntry("SUB", 0x1C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "SUBF": OpcodeEntry("SUBF", 0x5C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "TD": OpcodeEntry("TD", 0xE0, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "TIX": OpcodeEntry("TIX", 0x2C, InstructionFormat.FORMAT3, OperandType.MEMORY),
    "WD": OpcodeEntry("WD", 0xDC, InstructionFormat.FORMAT3, OperandType.MEMORY),
}

DIRECTIVES: Set[str] = {
    "START", "END", "BYTE", "WORD", "RESB", "RESW", "BASE", "NOBASE", "LTORG"
}


class SymbolTable:
    def __init__(self):
        self._symbols: Dict[str, SymbolInfo] = {}

    def insert(self, name: str, address: int, line_defined: int, is_relative: bool = True) -> Optional[str]:
        """
        Inserts a symbol. Returns error message if duplicate, None on success.
        """
        if name in self._symbols:
            return f"Duplicate symbol definition: '{name}' previously defined on line {self._symbols[name].line_defined}"
        self._symbols[name] = SymbolInfo(name, address, line_defined, is_relative)
        return None

    def lookup(self, name: str) -> Optional[SymbolInfo]:
        return self._symbols.get(name)

    def contains(self, name: str) -> bool:
        return name in self._symbols

    def all_symbols(self) -> Dict[str, SymbolInfo]:
        return dict(self._symbols)


class LiteralTable:
    def __init__(self):
        self._literals: Dict[str, LiteralInfo] = {}
        # Order of literal arrival
        self._order: List[str] = []

    def record_literal(self, lit_str: str) -> Optional[str]:
        """
        Records a literal string (e.g. =C'EOF' or =X'05').
        Validates format and returns error message on syntax failure.
        """
        if lit_str in self._literals:
            return None  # Reuse existing entry

        data_bytes, error = self._parse_literal_bytes(lit_str)
        if error:
            return error

        info = LiteralInfo(
            literal=lit_str,
            data_bytes=data_bytes,
            length=len(data_bytes),
            address=None,
            is_allocated=False
        )
        self._literals[lit_str] = info
        self._order.append(lit_str)
        return None

    def _parse_literal_bytes(self, lit_str: str) -> (Optional[bytes], Optional[str]):
        if not lit_str.startswith('='):
            return None, f"Literal must begin with '=': {lit_str}"
        body = lit_str[1:]
        if len(body) < 3:
            return None, f"Malformed literal: {lit_str}"

        type_char = body[0].upper()
        if body[1] != "'" or not body.endswith("'"):
            return None, f"Malformed literal quotes: {lit_str}"

        content = body[2:-1]

        if type_char == 'C':
            # Characters to ASCII bytes
            return content.encode('ascii'), None
        elif type_char == 'X':
            # Hex digits
            if len(content) % 2 != 0:
                return None, f"Hex literal must contain an even number of hex digits: {lit_str}"
            try:
                b = bytes.fromhex(content)
                return b, None
            except ValueError:
                return None, f"Invalid hexadecimal characters in literal: {lit_str}"
        else:
            return None, f"Unknown literal type '{type_char}' in {lit_str}. Expected C'...' or X'...'"

    def get_pending_literals(self) -> List[LiteralInfo]:
        """Returns all unallocated literals in insertion order."""
        return [self._literals[k] for k in self._order if not self._literals[k].is_allocated]

    def allocate_literal(self, lit_str: str, address: int):
        if lit_str in self._literals:
            self._literals[lit_str].address = address
            self._literals[lit_str].is_allocated = True

    def lookup(self, lit_str: str) -> Optional[LiteralInfo]:
        return self._literals.get(lit_str)

    def all_literals(self) -> Dict[str, LiteralInfo]:
        return dict(self._literals)
