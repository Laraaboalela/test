"""
Command-line interface for the SIC/XE Two-Pass Assembler.
"""

import sys
import os
import argparse
from typing import List, Optional

from src.pass1 import run_pass1
from src.pass2 import run_pass2


def assemble(source_path: str, output_path: Optional[str] = None, show_listing: bool = False) -> int:
    """
    Assembles a SIC/XE source file.
    Returns 0 on success, 1 on failure.
    """
    if not os.path.exists(source_path):
        print(f"Error: Source file '{source_path}' not found.", file=sys.stderr)
        return 1

    try:
        with open(source_path, 'r', encoding='utf-8') as f:
            raw_lines = f.readlines()
    except Exception as e:
        print(f"Error reading source file '{source_path}': {e}", file=sys.stderr)
        return 1

    print(f"=== Assembling: {source_path} ===")

    # Pass 1
    p1 = run_pass1(raw_lines)
    if p1.has_errors:
        print("\nAssembly failed during Pass 1:")
        for diag in p1.diagnostics:
            if diag.is_error:
                print(f"  {diag}", file=sys.stderr)
            else:
                print(f"  {diag}")
        return 1

    # Pass 2
    p2 = run_pass2(p1)
    if p2.has_errors:
        print("\nAssembly failed during Pass 2:")
        for diag in p2.diagnostics:
            if diag.is_error:
                print(f"  {diag}", file=sys.stderr)
            else:
                print(f"  {diag}")
        return 1

    # Output listing if requested
    if show_listing:
        print("\n--- SYMBOL TABLE (SYMTAB) ---")
        for sym, info in sorted(p1.symtab.all_symbols().items()):
            print(f"  {sym:<10} 0x{info.address:06X} (defined on line {info.line_defined})")

        print("\n--- LITERAL TABLE (LITTAB) ---")
        for lit, info in sorted(p1.littab.all_literals().items()):
            addr_str = f"0x{info.address:06X}" if info.address is not None else "UNALLOCATED"
            print(f"  {lit:<10} Length: {info.length}  Address: {addr_str}")

    # Display generated object records
    print("\n--- GENERATED OBJECT PROGRAM ---")
    for rec in p2.object_lines:
        print(rec)

    # Write to file
    if not output_path:
        base_name, _ = os.path.splitext(source_path)
        output_path = base_name + ".obj"

    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for rec in p2.object_lines:
                f.write(rec + "\n")
        print(f"\nSuccessfully written object file to: {output_path}")
    except Exception as e:
        print(f"Error writing object file '{output_path}': {e}", file=sys.stderr)
        return 1

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Two-Pass SIC/XE Assembler (Command-Line Application)"
    )
    parser.add_argument("source", help="Path to the assembly source file (.asm)")
    parser.add_argument("-o", "--output", help="Optional path to output object file (.obj)", default=None)
    parser.add_argument("-v", "--verbose", help="Show symbol and literal tables and detailed listing", action="store_true")

    args = parser.parse_args()
    ret = assemble(args.source, args.output, show_listing=args.verbose)
    sys.exit(ret)


if __name__ == "__main__":
    main()
