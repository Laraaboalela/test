"""
Source parser for the SIC/XE Assembler.
Supports both free-format and column-oriented SIC/XE assembly files,
preserving characters inside quoted strings.
"""

import re
from typing import List, Tuple, Optional
from .models import ParsedStatement, OperandType
from .tables import OPTAB, DIRECTIVES


def tokenize_line(line: str) -> List[str]:
    """
    Tokenizes an assembly line while preserving quoted strings:
    e.g. C'HELLO WORLD' or =X'05' or '...'
    """
    tokens = []
    i = 0
    n = len(line)

    while i < n:
        # Skip whitespace
        while i < n and line[i].isspace():
            i += 1
        if i >= n:
            break

        # Check for start of full comment
        if line[i] == '.':
            tokens.append(line[i:].rstrip('\r\n'))
            break

        # Accumulate token
        token_chars = []
        in_quote = False
        quote_char = None

        while i < n:
            c = line[i]
            if not in_quote:
                if c.isspace():
                    break
                if c == '.':
                    # Comment starting at '.' outside quotes
                    break
                if c in ("'", '"'):
                    in_quote = True
                    quote_char = c
                    token_chars.append(c)
                else:
                    token_chars.append(c)
            else:
                token_chars.append(c)
                if c == quote_char:
                    # Closing quote
                    in_quote = False
                    quote_char = None
            i += 1

        if token_chars:
            tokens.append("".join(token_chars))

        # If we broke on '.', capture rest as comment token
        if i < n and line[i] == '.' and not in_quote:
            tokens.append(line[i:].rstrip('\r\n'))
            break

    return tokens


def parse_line(raw_line: str, line_number: int) -> ParsedStatement:
    """
    Parses a single source line into a ParsedStatement.
    """
    stripped = raw_line.strip()
    if not stripped:
        return ParsedStatement(
            line_number=line_number,
            raw_line=raw_line,
            is_comment_or_empty=True
        )

    if stripped.startswith('.'):
        return ParsedStatement(
            line_number=line_number,
            raw_line=raw_line,
            comment=stripped,
            is_comment_or_empty=True
        )

    tokens = tokenize_line(raw_line)
    if not tokens:
        return ParsedStatement(
            line_number=line_number,
            raw_line=raw_line,
            is_comment_or_empty=True
        )

    # Determine if there is a label
    # In standard convention: if first char is not whitespace, first token is label
    starts_with_whitespace = raw_line[0].isspace()

    label: Optional[str] = None
    mnemonic: Optional[str] = None
    operand: Optional[str] = None
    comment: Optional[str] = None

    idx = 0
    if not starts_with_whitespace:
        label = tokens[idx]
        idx += 1

    if idx < len(tokens):
        raw_mnem = tokens[idx]
        idx += 1
    else:
        # Line has only a label
        return ParsedStatement(
            line_number=line_number,
            raw_line=raw_line,
            label=label
        )

    is_extended = False
    clean_mnem = raw_mnem
    if clean_mnem.startswith('+'):
        is_extended = True
        clean_mnem = clean_mnem[1:]
    clean_mnem = clean_mnem.upper()

    mnemonic = clean_mnem

    # Check if mnemonic takes NO operand
    is_directive = mnemonic in DIRECTIVES
    takes_no_operand = False

    if is_directive:
        if mnemonic in ("LTORG", "NOBASE"):
            takes_no_operand = True
    elif mnemonic in OPTAB:
        if OPTAB[mnemonic].operand_type == OperandType.NONE:
            takes_no_operand = True

    if not takes_no_operand:
        if idx < len(tokens):
            if not tokens[idx].startswith('.'):
                operand = tokens[idx]
                idx += 1

    # Remaining tokens constitute comments
    if idx < len(tokens):
        comment = " ".join(tokens[idx:])

    return ParsedStatement(
        line_number=line_number,
        raw_line=raw_line,
        label=label,
        mnemonic=mnemonic,
        is_extended=is_extended,
        operand=operand,
        comment=comment,
        is_directive=is_directive
    )
