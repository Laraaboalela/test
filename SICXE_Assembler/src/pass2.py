"""
Pass 2 of the SIC/XE Assembler.
Performs instruction encoding, forward reference resolution,
and object file record generation (H, T, M, E records).
"""

from typing import List, Optional, Tuple, Dict
from .models import (
    ParsedStatement,
    InstructionFormat,
    AddressingMode,
    OperandType,
    REGISTER_CODES,
    Diagnostic,
)
from .tables import OPTAB, DIRECTIVES
from .pass1 import Pass1Result


class Pass2Result:
    def __init__(self):
        self.object_lines: List[str] = []
        self.diagnostics: List[Diagnostic] = []
        self.listing_lines: List[str] = []

    @property
    def has_errors(self) -> bool:
        return any(d.is_error for d in self.diagnostics)


def run_pass2(pass1_result: Pass1Result) -> Pass2Result:
    result = Pass2Result()
    result.diagnostics.extend(pass1_result.diagnostics)

    if pass1_result.has_errors:
        return result

    active_base: Optional[int] = None
    symtab = pass1_result.symtab
    littab = pass1_result.littab

    # List of (locctr, hex_string, byte_length) for initialized object bytes
    generated_items: List[Tuple[int, str, int]] = []
    mod_records: List[str] = []

    for stmt in pass1_result.statements:
        if stmt.is_comment_or_empty:
            continue

        mnem = stmt.mnemonic
        locctr = stmt.locctr

        if mnem == "START":
            continue

        elif mnem == "END":
            continue

        elif mnem == "BASE":
            if not stmt.operand:
                result.diagnostics.append(Diagnostic(stmt.line_number, "BASE directive missing operand", is_error=True))
            else:
                op = stmt.operand.strip()
                if symtab.contains(op):
                    active_base = symtab.lookup(op).address
                else:
                    try:
                        active_base = int(op, 16) if op.startswith("0x") else int(op)
                    except ValueError:
                        result.diagnostics.append(
                            Diagnostic(stmt.line_number, f"Undefined symbol or invalid address in BASE directive: '{op}'", is_error=True)
                        )
            continue

        elif mnem == "NOBASE":
            active_base = None
            continue

        elif mnem == "LTORG":
            continue

        elif mnem == "LITERAL":
            # Literal constant emitted by LTORG or END
            lit_info = littab.lookup(stmt.operand)
            if lit_info:
                hex_code = lit_info.data_bytes.hex().upper()
                generated_items.append((locctr, hex_code, len(lit_info.data_bytes)))
                stmt.generated_bytes = lit_info.data_bytes
            continue

        elif mnem == "RESB" or mnem == "RESW":
            # Reserved storage generates no object code
            continue

        elif mnem == "BYTE":
            op = stmt.operand.strip()
            if op.startswith("C'") and op.endswith("'") and len(op) >= 3:
                raw_chars = op[2:-1]
                data = raw_chars.encode('ascii')
                hex_code = data.hex().upper()
                generated_items.append((locctr, hex_code, len(data)))
                stmt.generated_bytes = data
            elif op.startswith("X'") and op.endswith("'") and len(op) >= 3:
                hex_str = op[2:-1]
                if len(hex_str) % 2 != 0:
                    result.diagnostics.append(
                        Diagnostic(stmt.line_number, f"BYTE X'...' requires even number of hex digits: '{op}'", is_error=True)
                    )
                else:
                    try:
                        data = bytes.fromhex(hex_str)
                        hex_code = data.hex().upper()
                        generated_items.append((locctr, hex_code, len(data)))
                        stmt.generated_bytes = data
                    except ValueError:
                        result.diagnostics.append(
                            Diagnostic(stmt.line_number, f"Invalid hexadecimal bytes in BYTE '{op}'", is_error=True)
                        )
            else:
                result.diagnostics.append(
                    Diagnostic(stmt.line_number, f"Malformed BYTE operand: '{op}'", is_error=True)
                )
            continue

        elif mnem == "WORD":
            op = stmt.operand.strip()
            # Can be integer or symbol
            val = None
            is_symbol = False
            if symtab.contains(op):
                val = symtab.lookup(op).address
                is_symbol = True
            else:
                try:
                    val = int(op, 0)
                except ValueError:
                    result.diagnostics.append(
                        Diagnostic(stmt.line_number, f"Undefined symbol or invalid integer in WORD operand: '{op}'", is_error=True)
                    )

            if val is not None:
                # 24-bit word
                if val < -8388608 or val > 16777215:
                    result.diagnostics.append(
                        Diagnostic(stmt.line_number, f"WORD value {val} out of 24-bit range", is_error=True)
                    )
                val_24 = val & 0xFFFFFF
                hex_code = f"{val_24:06X}"
                generated_items.append((locctr, hex_code, 3))
                stmt.generated_bytes = bytes.fromhex(hex_code)

                if is_symbol:
                    # Word referencing a relocatable address generates a 6 half-byte M record
                    offset = locctr - pass1_result.start_address
                    mod_records.append(f"M^{offset:06X}^06")
            continue

        elif mnem in OPTAB:
            op_entry = OPTAB[mnem]
            fmt = op_entry.format
            opcode = op_entry.opcode

            # Format 1
            if fmt == InstructionFormat.FORMAT1:
                hex_code = f"{opcode:02X}"
                generated_items.append((locctr, hex_code, 1))
                stmt.generated_bytes = bytes.fromhex(hex_code)
                continue

            # Format 2
            elif fmt == InstructionFormat.FORMAT2:
                code_bytes, err = _encode_format2(stmt, op_entry)
                if err:
                    result.diagnostics.append(Diagnostic(stmt.line_number, err, is_error=True))
                else:
                    hex_code = code_bytes.hex().upper()
                    generated_items.append((locctr, hex_code, 2))
                    stmt.generated_bytes = code_bytes
                continue

            # Format 3 or Format 4
            elif fmt == InstructionFormat.FORMAT3:
                if stmt.is_extended:
                    # Format 4
                    code_bytes, m_rec, err = _encode_format4(
                        stmt, opcode, symtab, littab, pass1_result.start_address
                    )
                    if err:
                        result.diagnostics.append(Diagnostic(stmt.line_number, err, is_error=True))
                    else:
                        hex_code = code_bytes.hex().upper()
                        generated_items.append((locctr, hex_code, 4))
                        stmt.generated_bytes = code_bytes
                        if m_rec:
                            mod_records.append(m_rec)
                else:
                    # Format 3
                    code_bytes, err = _encode_format3(
                        stmt, opcode, symtab, littab, active_base
                    )
                    if err:
                        result.diagnostics.append(Diagnostic(stmt.line_number, err, is_error=True))
                    else:
                        hex_code = code_bytes.hex().upper()
                        generated_items.append((locctr, hex_code, 3))
                        stmt.generated_bytes = code_bytes
                continue

        else:
            result.diagnostics.append(
                Diagnostic(stmt.line_number, f"Unknown operation '{mnem}' during code generation", is_error=True)
            )

    if result.has_errors:
        return result

    # Generate Object File Records
    # 1. Header Record: H^name  ^start^length
    prog_name = f"{pass1_result.program_name:<6}"[:6]
    h_rec = f"H^{prog_name}^{pass1_result.start_address:06X}^{pass1_result.program_length:06X}"
    result.object_lines.append(h_rec)

    # 2. Text Records: max 30 bytes (0x1E) per record, broken on gaps or limit
    t_records = _generate_text_records(generated_items)
    result.object_lines.extend(t_records)

    # 3. Modification Records
    result.object_lines.extend(mod_records)

    # 4. End Record: E^entry_address
    entry_addr = pass1_result.start_address
    if pass1_result.end_operand:
        end_op = pass1_result.end_operand.strip()
        if symtab.contains(end_op):
            entry_addr = symtab.lookup(end_op).address
        else:
            try:
                entry_addr = int(end_op, 16) if end_op.startswith("0x") else int(end_op)
            except ValueError:
                result.diagnostics.append(
                    Diagnostic(len(pass1_result.statements), f"Undefined execution entry symbol in END: '{end_op}'", is_error=True)
                )
    elif pass1_result.first_exec_address is not None:
        entry_addr = pass1_result.first_exec_address

    if result.has_errors:
        return result

    e_rec = f"E^{entry_addr:06X}"
    result.object_lines.append(e_rec)

    return result


def _encode_format2(stmt: ParsedStatement, op_entry) -> Tuple[Optional[bytes], Optional[str]]:
    opcode = op_entry.opcode
    op_type = op_entry.operand_type
    operand = stmt.operand.strip() if stmt.operand else ""

    r1 = 0
    r2 = 0

    if op_type == OperandType.REGISTER:
        # e.g. CLEAR X, TIXR B
        if not operand:
            return None, f"{op_entry.mnemonic} requires a register operand"
        reg = operand.upper()
        if reg not in REGISTER_CODES:
            return None, f"Invalid register '{reg}' for {op_entry.mnemonic}"
        r1 = REGISTER_CODES[reg]
        r2 = 0

    elif op_type == OperandType.TWO_REGISTERS:
        # e.g. COMPR A, B
        parts = [p.strip().upper() for p in operand.split(',')]
        if len(parts) != 2:
            return None, f"{op_entry.mnemonic} requires two register operands separated by comma (e.g. A,B)"
        reg1, reg2 = parts[0], parts[1]
        if reg1 not in REGISTER_CODES:
            return None, f"Invalid register '{reg1}' for {op_entry.mnemonic}"
        if reg2 not in REGISTER_CODES:
            return None, f"Invalid register '{reg2}' for {op_entry.mnemonic}"
        r1 = REGISTER_CODES[reg1]
        r2 = REGISTER_CODES[reg2]

    elif op_type == OperandType.REGISTER_AND_NUM:
        # e.g. SHIFTL A, 4 or SHIFTR S, 16
        # Count is from 1 to 16, encoded as count - 1 in the second field
        parts = [p.strip() for p in operand.split(',')]
        if len(parts) != 2:
            return None, f"{op_entry.mnemonic} requires register and count operands (e.g. A, 4)"
        reg = parts[0].upper()
        if reg not in REGISTER_CODES:
            return None, f"Invalid register '{reg}' for {op_entry.mnemonic}"
        try:
            count = int(parts[1])
            if count < 1 or count > 16:
                return None, f"{op_entry.mnemonic} shift count must be between 1 and 16 (got {count})"
            r1 = REGISTER_CODES[reg]
            r2 = (count - 1) & 0xF
        except ValueError:
            return None, f"Invalid numeric shift count '{parts[1]}' for {op_entry.mnemonic}"

    elif op_type == OperandType.NUMBER:
        # e.g. SVC 0 to 15: service number in first field, zero in second
        if not operand:
            return None, f"SVC requires a service number operand (0..15)"
        try:
            svc_num = int(operand)
            if svc_num < 0 or svc_num > 15:
                return None, f"SVC service number must be between 0 and 15 (got {svc_num})"
            r1 = svc_num & 0xF
            r2 = 0
        except ValueError:
            return None, f"Invalid numeric service number '{operand}' for SVC"

    return bytes([opcode, (r1 << 4) | r2]), None


def _encode_format3(
    stmt: ParsedStatement,
    opcode: int,
    symtab,
    littab,
    active_base: Optional[int]
) -> Tuple[Optional[bytes], Optional[str]]:
    mnem = stmt.mnemonic
    operand = stmt.operand.strip() if stmt.operand else ""

    # Ordinary RSUB takes no operand
    if mnem == "RSUB":
        # Simple addressing n=1, i=1, x=0, b=0, p=0, e=0, disp=0
        # 4C | 0x03 = 0x4F -> 4F0000
        return bytes([0x4F, 0x00, 0x00]), None

    if not operand:
        return None, f"Format 3 instruction '{mnem}' requires an operand"

    # 1. Determine addressing mode (n, i flags)
    n = 1
    i = 1
    if operand.startswith('#'):
        n = 0
        i = 1
        operand = operand[1:]
    elif operand.startswith('@'):
        n = 1
        i = 0
        operand = operand[1:]

    # 2. Check for indexed addressing (,X)
    x = 0
    if operand.upper().endswith(',X') or operand.upper().endswith(', X'):
        if n == 0 or i == 0:
            return None, f"Indexed addressing (,X) cannot be combined with immediate (#) or indirect (@) addressing"
        x = 1
        operand = operand[:-2].rstrip(', ').strip()

    # 3. Determine target address or immediate value
    target_address: Optional[int] = None
    is_immediate_number = False

    if n == 0 and i == 1:
        # Immediate operand: test if it is a numeric literal first
        try:
            target_address = int(operand, 0)
            is_immediate_number = True
        except ValueError:
            # Immediate symbol, e.g. #LENGTH
            if symtab.contains(operand):
                target_address = symtab.lookup(operand).address
            else:
                return None, f"Undefined symbol in immediate operand: '{operand}'"
    elif operand.startswith('='):
        # Literal operand
        lit_info = littab.lookup(operand)
        if not lit_info or lit_info.address is None:
            return None, f"Unresolved literal '{operand}' in Pass 2"
        target_address = lit_info.address
    else:
        # Standard symbol
        if symtab.contains(operand):
            target_address = symtab.lookup(operand).address
        else:
            return None, f"Undefined symbol: '{operand}'"

    # 4. Calculate displacement and set b, p flags
    b = 0
    p = 0
    e = 0
    disp = 0

    if is_immediate_number:
        # Absolute immediate value
        if 0 <= target_address <= 4095:
            disp = target_address
            b = 0
            p = 0
        elif -2048 <= target_address < 0:
            disp = target_address & 0xFFF
            b = 0
            p = 0
        else:
            return None, f"Immediate numeric constant {target_address} out of 12-bit range; explicit '+' required for Format 4"
    else:
        # Relocatable or symbol address: Try PC-relative first
        pc = stmt.locctr + 3
        pc_disp = target_address - pc

        if -2048 <= pc_disp <= 2047:
            p = 1
            b = 0
            disp = pc_disp & 0xFFF
        elif active_base is not None:
            base_disp = target_address - active_base
            if 0 <= base_disp <= 4095:
                b = 1
                p = 0
                disp = base_disp & 0xFFF
            else:
                return None, (
                    f"Displacement out of range for Format 3 '{stmt.raw_line.strip()}': "
                    f"PC-disp={pc_disp} (must be -2048..2047), Base-disp={base_disp} (must be 0..4095). "
                    f"Explicit '+' required for Format 4."
                )
        else:
            return None, (
                f"PC-relative displacement {pc_disp} out of range (-2048..2047) and BASE register is not set. "
                f"Explicit '+' required for Format 4."
            )

    # 5. Pack 3 bytes
    byte0 = (opcode & 0xFC) | (n << 1) | i
    byte1 = (x << 7) | (b << 6) | (p << 5) | (e << 4) | ((disp >> 8) & 0x0F)
    byte2 = disp & 0xFF

    return bytes([byte0, byte1, byte2]), None


def _encode_format4(
    stmt: ParsedStatement,
    opcode: int,
    symtab,
    littab,
    program_origin: int
) -> Tuple[Optional[bytes], Optional[str], Optional[str]]:
    mnem = stmt.mnemonic
    operand = stmt.operand.strip() if stmt.operand else ""

    if mnem == "RSUB":
        # +RSUB encodes as 4F100000
        return bytes([0x4F, 0x10, 0x00, 0x00]), None, None

    if not operand:
        return None, None, f"Format 4 instruction '+{mnem}' requires an operand"

    n = 1
    i = 1
    if operand.startswith('#'):
        n = 0
        i = 1
        operand = operand[1:]
    elif operand.startswith('@'):
        n = 1
        i = 0
        operand = operand[1:]

    x = 0
    if operand.upper().endswith(',X') or operand.upper().endswith(', X'):
        if n == 0 or i == 0:
            return None, None, f"Indexed addressing (,X) cannot be combined with immediate or indirect addressing"
        x = 1
        operand = operand[:-2].rstrip(', ').strip()

    target_address: Optional[int] = None
    is_immediate_number = False

    if n == 0 and i == 1:
        try:
            target_address = int(operand, 0)
            is_immediate_number = True
        except ValueError:
            if symtab.contains(operand):
                target_address = symtab.lookup(operand).address
            else:
                return None, None, f"Undefined symbol in immediate operand: '{operand}'"
    elif operand.startswith('='):
        lit_info = littab.lookup(operand)
        if not lit_info or lit_info.address is None:
            return None, None, f"Unresolved literal '{operand}' in Pass 2"
        target_address = lit_info.address
    else:
        if symtab.contains(operand):
            target_address = symtab.lookup(operand).address
        else:
            return None, None, f"Undefined symbol: '{operand}'"

    if target_address < 0 or target_address > 0xFFFFF:
        return None, None, f"Target address 0x{target_address:X} out of 20-bit address range for Format 4"

    b = 0
    p = 0
    e = 1

    byte0 = (opcode & 0xFC) | (n << 1) | i
    byte1 = (x << 7) | (b << 6) | (p << 5) | (e << 4) | ((target_address >> 16) & 0x0F)
    byte2 = (target_address >> 8) & 0xFF
    byte3 = target_address & 0xFF

    # Generates Modification record only for relocatable fields
    # "A relocatable Format 4 field starts in the low half of the byte after the opcode byte and spans 05 half-bytes."
    # "In the book's short M record, the location is a byte offset from the program origin.
    #  Calculate it by subtracting that origin from the field's starting byte address."
    m_record = None
    if not is_immediate_number:
        field_byte_addr = stmt.locctr + 1
        offset = field_byte_addr - program_origin
        m_record = f"M^{offset:06X}^05"

    return bytes([byte0, byte1, byte2, byte3]), m_record, None


def _generate_text_records(items: List[Tuple[int, str, int]]) -> List[str]:
    """
    Groups object bytes into T records with caret separators:
    T^start_addr^byte_count^group1^group2^...
    A new record starts when:
      - next bytes would exceed 30 bytes (0x1E)
      - there is an address gap (locctr != expected_next_locctr)
    """
    if not items:
        return []

    records: List[str] = []
    current_start: Optional[int] = None
    current_expected: int = 0
    current_bytes: int = 0
    current_groups: List[str] = []

    for addr, hex_str, byte_len in items:
        if current_start is None:
            # First item in a record
            current_start = addr
            current_expected = addr + byte_len
            current_bytes = byte_len
            current_groups = [hex_str]
        else:
            # Check for address gap or exceeding 30 bytes
            is_gap = (addr != current_expected)
            exceeds_limit = (current_bytes + byte_len > 30)

            if is_gap or exceeds_limit:
                # Flush current record
                rec = f"T^{current_start:06X}^{current_bytes:02X}^" + "^".join(current_groups)
                records.append(rec)

                # Start new record
                current_start = addr
                current_expected = addr + byte_len
                current_bytes = byte_len
                current_groups = [hex_str]
            else:
                current_groups.append(hex_str)
                current_bytes += byte_len
                current_expected += byte_len

    if current_start is not None and current_groups:
        rec = f"T^{current_start:06X}^{current_bytes:02X}^" + "^".join(current_groups)
        records.append(rec)

    return records
