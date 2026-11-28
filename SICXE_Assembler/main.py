#!/usr/bin/env python3
"""
Entry-point script for the Two-Pass SIC/XE Assembler.
Enables execution directly from the repository root:
    python main.py <source.asm>
"""

import sys
import os

# Add src to python path if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.main import main

if __name__ == "__main__":
    main()
