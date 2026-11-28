"""
Pass 1 of the SIC/XE Assembler.
Assigns addresses (LOCCTR), builds the Symbol Table (SYMTAB),
and records literals in the Literal Table (LITTAB).
"""

from typing import List, Tuple, Optional
from .models import (
    ParsedStatement,
    InstructionFormat,
    Diagnostic,
)
from .tables import OPTAB, DIRECTIVES, SymbolTable, LiteralTable


class Pass1Result:
    def __init__(self):
        self.statements: List[ParsedStatement] = []
        self.symtab = SymbolTable()
        self.littab = LiteralTable()
        self.start_address: int = 0
        self.program_name: str = ""
        self.program_length: int = 0
        self.first_exec_address: Optional[int] = None
        self.end_operand: Optional[str] = None
        self.diagnostics: List[Diagnostic] = []

    @property
    def has_errors(self) -> bool:
        return any(d.is_error for d in self.diagnostics)


def run_pass1(raw_lines: List[str]) -> Pass1Result:
    from .parser import parse_line

    result = Pass1Result()
    locctr = 0
    start_seen = False
    end_seen = False

    parsed_lines: List[ParsedStatement] = []
    for line_idx, line in enumerate(raw_lines, start=1):
        stmt = parse_line(line, line_idx)
        parsed_lines.append(stmt)

    for stmt in parsed_lines:
        if stmt.is_comment_or_empty:
            result.statements.append(stmt)
            continue

        if end_seen:
            result.diagnostics.append(
                Diagnostic(stmt.line_number, "Statements found after END directive", is_error=True)
            )
            result.statements.append(stmt)
            continue

        mnem = stmt.mnemonic

        # 1. Handle START directive
        if mnem == "START":
            if start_seen:
                result.diagnostics.append(
                    Diagnostic(stmt.line_number, "Duplicate START directive", is_error=True)
                )
            start_seen = True
            result.program_name = stmt.label if stmt.label else "NONAME"
            if len(result.program_name) > 6:
                result.diagnostics.append(
                    Diagnostic(stmt.line_number, f"Program name '{result.program_name}' truncated to 6 characters", is_error=False)
                )
                result.program_name = result.program_name[:6]

            if stmt.operand:
                try:
                    locctr = int(stmt.operand, 16)
                except ValueError:
                    result.diagnostics.append(
                        Diagnostic(stmt.line_number, f"Invalid hexadecimal start address '{stmt.operand}'", is_error=True)
                    )
                    locctr = 0
            else:
                locctr = 0

            result.start_address = locctr
            stmt.locctr = locctr
            stmt.size = 0
            result.statements.append(stmt)
            continue

        if not start_seen:
            # First statement without START
            start_seen = True
            result.start_address = 0
            locctr = 0
            result.program_name = "NONAME"

        stmt.locctr = locctr

        # 2. Track first executable instruction
        if result.first_exec_address is None and not stmt.is_directive and mnem in OPTAB:
            result.first_exec_address = locctr

        # 3. Handle Label definition
        if stmt.label:
            err = result.symtab.insert(stmt.label, locctr, stmt.line_number)
            if err:
                result.diagnostics.append(Diagnostic(stmt.line_number, err, is_error=True))

        # 4. Check for literal operand
        if stmt.operand and stmt.operand.startswith('='):
            lit_err = result.littab.record_literal(stmt.operand)
            if lit_err:
                result.diagnostics.append(Diagnostic(stmt.line_number, lit_err, is_error=True))

        # 5. Determine size and update LOCCTR
        size = 0

        if stmt.is_directive:
            if mnem == "END":
                end_seen = True
                result.end_operand = stmt.operand
                stmt.size = 0
                result.statements.append(stmt)

                # Allocate pending literals at END
                pending = result.littab.get_pending_literals()
                for lit in pending:
                    result.littab.allocate_literal(lit.literal, locctr)
                    lit_stmt = ParsedStatement(
                        line_number=stmt.line_number,
                        raw_line=f"*       {lit.literal}",
                        label="*",
                        operand=lit.literal,
                        locctr=locctr,
                        size=lit.length,
                        is_directive=True,
                        mnemonic="LITERAL"
                    )
                    result.statements.append(lit_stmt)
                    locctr += lit.length
                continue

            elif mnem == "LTORG":
                stmt.size = 0
                result.statements.append(stmt)

                # Allocate pending literals at LTORG
                pending = result.littab.get_pending_literals()
                for lit in pending:
                    result.littab.allocate_literal(lit.literal, locctr)
                    lit_stmt = ParsedStatement(
                        line_number=stmt.line_number,
                        raw_line=f"*       {lit.literal}",
                        label="*",
                        operand=lit.literal,
                        locctr=locctr,
                        size=lit.length,
                        is_directive=True,
                        mnemonic="LITERAL"
                    )
                    result.statements.append(lit_stmt)
                    locctr += lit.length
                continue

            elif mnem == "BYTE":
                if not stmt.operand:
                    result.diagnostics.append(Diagnostic(stmt.line_number, "BYTE directive missing operand", is_error=True))
                    size = 0
                else:
                    op = stmt.operand
                    if op.startswith("C'") and op.endswith("'") and len(op) >= 3:
                        size = len(op) - 3
                    elif op.startswith("X'") and op.endswith("'") and len(op) >= 3:
                        hex_str = op[2:-1]
                        if len(hex_str) % 2 != 0:
                            result.diagnostics.append(
                                Diagnostic(stmt.line_number, f"BYTE X'...' must have an even number of hex digits: {op}", is_error=True)
                            )
                        size = len(hex_str) // 2
                    else:
                        result.diagnostics.append(
                            Diagnostic(stmt.line_number, f"Malformed BYTE constant: {op}. Expected C'...' or X'...'", is_error=True)
                        )
                        size = 0

            elif mnem == "WORD":
                size = 3

            elif mnem == "RESB":
                if not stmt.operand:
                    result.diagnostics.append(Diagnostic(stmt.line_number, "RESB missing count", is_error=True))
                    size = 0
                else:
                    try:
                        count = int(stmt.operand)
                        if count < 0:
                            result.diagnostics.append(Diagnostic(stmt.line_number, "RESB count cannot be negative", is_error=True))
                            count = 0
                        size = count
                    except ValueError:
                        result.diagnostics.append(Diagnostic(stmt.line_number, f"Invalid RESB count '{stmt.operand}'", is_error=True))
                        size = 0

            elif mnem == "RESW":
                if not stmt.operand:
                    result.diagnostics.append(Diagnostic(stmt.line_number, "RESW missing count", is_error=True))
                    size = 0
                else:
                    try:
                        count = int(stmt.operand)
                        if count < 0:
                            result.diagnostics.append(Diagnostic(stmt.line_number, "RESW count cannot be negative", is_error=True))
                            count = 0
                        size = 3 * count
                    except ValueError:
                        result.diagnostics.append(Diagnostic(stmt.line_number, f"Invalid RESW count '{stmt.operand}'", is_error=True))
                        size = 0

            elif mnem in ("BASE", "NOBASE"):
                size = 0

            else:
                result.diagnostics.append(Diagnostic(stmt.line_number, f"Unknown directive '{mnem}'", is_error=True))
                size = 0

        elif mnem in OPTAB:
            op_entry = OPTAB[mnem]
            if stmt.is_extended:
                if op_entry.format not in (InstructionFormat.FORMAT3,):
                    result.diagnostics.append(
                        Diagnostic(stmt.line_number, f"Instruction '{mnem}' format does not support Format 4 extension (+)", is_error=True)
                    )
                size = 4
            else:
                if op_entry.format == InstructionFormat.FORMAT1:
                    size = 1
                elif op_entry.format == InstructionFormat.FORMAT2:
                    size = 2
                elif op_entry.format == InstructionFormat.FORMAT3:
                    size = 3
                else:
                    size = 3
        else:
            result.diagnostics.append(
                Diagnostic(stmt.line_number, f"Unrecognized operation or instruction '{mnem}'", is_error=True)
            )
            size = 0

        stmt.size = size
        result.statements.append(stmt)
        locctr += size

        if locctr > 0xFFFFF:
            result.diagnostics.append(
                Diagnostic(stmt.line_number, f"Location counter 0x{locctr:X} exceeds 20-bit address limit (0xFFFFF)", is_error=True)
            )

    if not end_seen:
        result.diagnostics.append(
            Diagnostic(len(raw_lines), "Missing END directive in source program", is_error=True)
        )

    result.program_length = locctr - result.start_address
    return result
