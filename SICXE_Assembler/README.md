# Two-Pass SIC/XE Assembler

**Course:** ECE3502 – Systems Programming  
**Department:** Computer Engineering Department  
**Implementation Language:** Python 3.12+ (Standard Library only)  
**Execution Environment:** Cross-platform CLI (Windows Terminal / PowerShell / Bash)  

---

## 1. Project Overview & Objectives

This project implements a professional, robust **Two-Pass SIC/XE Assembler** command-line application (CLI) in Python. The assembler translates SIC/XE assembly language source programs into machine-executable object files using standard SIC/XE object record formats with caret (`^`) delimiters (`H`, `T`, `M`, and `E` records).

### Principal Features
- **Native SIC/XE Instruction Formats:**
  - **Format 1 (1 byte):** Single-byte instructions without operands (`FIX`, `FLOAT`, `HIO`, `NORM`, `SIO`, `TIO`).
  - **Format 2 (2 bytes):** Register and immediate numeric instructions (`CLEAR`, `TIXR`, `ADDR`, `COMPR`, `DIVR`, `MULR`, `RMO`, `SUBR`, `SHIFTL`, `SHIFTR`, `SVC`). Validates registers `A=0, X=1, L=2, B=3, S=4, T=5, F=6, PC=8, SW=9`, shift count ranges (1..16, encoded as `count - 1`), and SVC codes (0..15).
  - **Format 3 (3 bytes):** 6-bit opcode, full `n, i, x, b, p, e` flag computation with $e=0$, 12-bit displacement field. Computes PC-relative ($-2048 \le \text{disp} \le +2047$) and Base-relative ($0 \le \text{disp} \le 4095$) displacements.
  - **Format 4 (4 bytes):** Explicit `+` prefix, $e=1$, $b=0$, $p=0$, 20-bit absolute address field ($00000_{16} \dots FFFFF_{16}$). Emits local relocation Modification (`M`) records for relocatable symbols.
- **Addressing Modes:**
  - Simple addressing ($n=1, i=1$).
  - Immediate addressing ($n=0, i=1$, `#value` or `#symbol`).
  - Indirect addressing ($n=1, i=0$, `@symbol`).
  - Indexed addressing ($x=1$, `,X`). Enforces constraint that indexed addressing cannot combine with immediate or indirect addressing.
- **Assembler Directives:**
  - `START`: Initializes program name (padded to 6 characters) and origin LOCCTR.
  - `END`: Terminates source, flushes pending literals, sets execution entry point.
  - `BYTE`: Character (`C'...'`) and hexadecimal (`X'...'`) byte constants.
  - `WORD`: 24-bit signed integer or symbol address (generates 6 half-byte M-record for relocatable symbols).
  - `RESB`, `RESW`: Reserve storage without object bytes, automatically partitioning contiguous text (`T`) records across address gaps.
  - `BASE`, `NOBASE`: Enables and clears base register displacement calculation.
  - `LTORG`: Forces allocation of pending literals at current location counter.
- **Literal Table & Pooling (LITTAB):**
  - Character (`=C'...'`) and hexadecimal (`=X'...'`) literals.
  - Literal deduplication and memory reuse across pools.
- **Rigorous Error Diagnostics:**
  - Pinpoints line numbers and detailed reasons for duplicate symbols, undefined references, out-of-range displacements, invalid registers, and syntax violations.
  - Guarantees fail-safe execution: partial or corrupt object files are never generated upon error.

---

## 2. Repository Structure

```text
SICXE_Assembler/
├── src/
│   ├── __init__.py           # Package initialization
│   ├── models.py             # Data models, Enums, ParsedStatement, Diagnostics
│   ├── tables.py             # OPTAB, SYMTAB, LITTAB, Register table, Directives
│   ├── parser.py             # Quote-preserving lexical analyzer and parser
│   ├── pass1.py              # Pass 1: LOCCTR tracking, symbol & literal registration
│   ├── pass2.py              # Pass 2: Encoding, relocation, and object record emission
│   └── main.py               # Assembler CLI controller
├── test/
│   ├── dev_test1_basic.asm          # Dev test 1: Section 4.5 textbook verification
│   ├── dev_test2_base_format4.asm    # Dev test 2: Base-relative & Format 4 validation
│   ├── dev_test3_literals.asm       # Dev test 3: LTORG and literal deduplication
│   ├── dev_test4_invalid_inputs.asm # Dev test 4: Error diagnostics verification
│   └── actual/
│       ├── input1.asm        # Final Assessment Sample 1: Full-featured program
│       ├── output1.obj       # Generated object file for Sample 1
│       ├── input2.asm        # Final Assessment Sample 2: Boundary & stress tests
│       ├── output2.obj       # Generated object file for Sample 2
│       └── input3.asm        # Final Assessment Sample 3: Invalid input diagnostics
├── screenshot/
│   ├── run1.png              # CLI execution screenshot 1: Textbook example
│   ├── run2.png              # CLI execution screenshot 2: Full-featured assembly
│   ├── run3.png              # CLI execution screenshot 3: Boundary test run
│   └── run4.png              # CLI execution screenshot 4: Diagnostic error reporting
├── main.py                   # Root CLI entry point
├── .gitignore                # Excludes __pycache__, .venv, temp outputs, logs
└── README.md                 # Project documentation and specifications
```

---

## 3. Requirements & Execution Guide

### Prerequisites
- Python 3.8+ (tested on Python 3.12).
- Standard Python libraries only (`sys`, `os`, `argparse`, `typing`, `re`, `dataclasses`, `enum`). No external dependencies required for the assembler engine.

### Running the Assembler from Terminal / Command Line
The entry-point script `main.py` is located in the root directory:

```powershell
# Basic assembly (generates <source>.obj in same directory)
python main.py path/to/source.asm

# Assembly with custom output object file
python main.py test/actual/input1.asm -o test/actual/output1.obj

# Assembly with verbose symbol table and literal table display
python main.py test/actual/input1.asm -v
```

---

## 4. Two-Pass Architecture Explained

### Pass 1: Location Counter and Symbol Management
1. **Source Tokenization:** Reads lines, identifies labels, mnemonics, operands, and comments while strictly preserving characters and spaces inside quotes (`C'...'`, `X'...'`).
2. **Program Origin & Name:** Processes `START` directive to establish `LOCCTR` and stores a 6-character program name.
3. **Symbol Table (SYMTAB):** When a label is encountered, Pass 1 checks for duplicate definitions and assigns the current `LOCCTR` to the symbol.
4. **Literal Table (LITTAB):** Detects literal operands (`=C'...'`, `=X'...'`), parses their byte representations, and registers them in `LITTAB`.
5. **Instruction Sizing:** Queries `OPTAB` to determine instruction size (1, 2, 3, or 4 bytes for extended instructions). For directives, calculates storage size (`BYTE`, `WORD`, `RESB`, `RESW`).
6. **Literal Pool Allocation:** Emits pending literals into the program when encountering `LTORG` or `END`, advancing `LOCCTR`.
7. **Program Length:** Computes total program length: $\text{length} = \text{LOCCTR}_{\text{final}} - \text{LOCCTR}_{\text{start}}$.

### Pass 2: Instruction Encoding & Object Code Emission
1. **Addressing & Displacement Evaluation:**
   - Evaluates prefix `#` (immediate) and `@` (indirect).
   - Computes target address from `SYMTAB` or `LITTAB`.
   - **PC-Relative Addressing:** Calculates $\text{disp} = \text{target} - (\text{LOCCTR} + 3)$. If $-2048 \le \text{disp} \le 2047$, sets $p=1, b=0$.
   - **Base-Relative Addressing:** If PC-relative does not fit and `BASE` is active, calculates $\text{disp} = \text{target} - \text{BASE}$. If $0 \le \text{disp} \le 4095$, sets $b=1, p=0$.
   - If neither fits, reports an unencodable Format 3 error requiring explicit `+` (Format 4).
2. **Format 4 Encoding:** Encodes 20-bit target address with $e=1$. Emits a Modification Record (`M`) for relocatable symbols.
3. **Format 2 Encoding:** Translates registers into their 4-bit codes, encodes shift counts (`count - 1`), and SVC service numbers.
4. **Data Generation:** Encodes constants for `BYTE`, `WORD`, and literals.
5. **Object Records Generation:**
   - **Header Record (`H`):** `H^NAME  ^START^LENGTH`
   - **Text Record (`T`):** `T^START^LEN^OBJ1^OBJ2^...` (capped at 30 bytes / 0x1E; splits on `RESB`/`RESW` gaps).
   - **Modification Record (`M`):** `M^OFFSET^LENGTH_IN_HALF_BYTES` (offset from program origin).
   - **End Record (`E`):** `E^ENTRY_ADDRESS`

---

## 5. Verification & Test Evidence

### Development Tests (`/test`)
1. **`dev_test1_basic.asm`**: Verifies textbook Section 4.5 example. Output matches exact reference:
   ```text
   H^DEMO  ^000000^000013
   T^000000^0D^C8^A003^010005^0F2004^4B100010
   T^000010^03^4F0000
   M^00000A^05
   E^000000
   ```
2. **`dev_test2_base_format4.asm`**: Validates base-relative addressing across large storage gaps (2500 bytes), Format 4 with relocation records, and indirect jump.
3. **`dev_test3_literals.asm`**: Validates literal pooling with `LTORG`, literal reuse across pools, and emission at `END`.
4. **`dev_test4_invalid_inputs.asm`**: Verifies Pass 1 and Pass 2 error detection for duplicate symbols and malformed hex constants.

### Final Assessment Test Samples (`/test/actual`)
1. **`input1.asm`** $\rightarrow$ [output1.obj](file:///C:/Users/kim_Laura/.gemini/antigravity/scratch/SICXE_Assembler/test/actual/output1.obj): Comprehensive production program exercising all 4 formats, indexed, immediate, indirect, base-relative, literals, and relocation records.
2. **`input2.asm`** $\rightarrow$ [output2.obj](file:///C:/Users/kim_Laura/.gemini/antigravity/scratch/SICXE_Assembler/test/actual/output2.obj): Boundary test suite checking limits: $+2047$ and $-2048$ PC-relative boundaries, $+4095$ base displacement, 24-bit negative word limits (`-1`, `-8388608`), shift counts 1 and 16, and SVC 0 and 15.
3. **`input3.asm`**: Negative test suite demonstrating syntax checking, illegal flag combinations (indexed with immediate), and preventing output generation upon error.

### Terminal Run Screenshots (`/screenshot`)
- **[run1.png](file:///C:/Users/kim_Laura/.gemini/antigravity/scratch/SICXE_Assembler/screenshot/run1.png)**: CLI execution of Section 4.5 textbook verification.
- **[run2.png](file:///C:/Users/kim_Laura/.gemini/antigravity/scratch/SICXE_Assembler/screenshot/run2.png)**: CLI execution of Comprehensive Input 1 (`output1.obj`).
- **[run3.png](file:///C:/Users/kim_Laura/.gemini/antigravity/scratch/SICXE_Assembler/screenshot/run3.png)**: CLI execution of Boundary & Stress Input 2 (`output2.obj`).
- **[run4.png](file:///C:/Users/kim_Laura/.gemini/antigravity/scratch/SICXE_Assembler/screenshot/run4.png)**: CLI execution of Diagnostic Error Handling on Input 3.

---

## 6. Known Limitations
- The assembler strictly implements native SIC/XE formats 1-4. As specified in Section 4 of the project guidelines, macro processors, separate original SIC standard compatibility modes, program relocatable blocks (`USE`), control sections (`CSECT`), external definitions/references (`EXTDEF`, `EXTREF`), and linkers/loaders are outside the project baseline.
