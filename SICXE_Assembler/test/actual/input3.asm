. ================================================================
. Actual Test 3: Comprehensive Invalid Inputs & Diagnostics Test
. Verifies that the assembler detects:
.   1. Invalid registers in Format 2
.   2. Out-of-bounds shift counts (<1 or >16)
.   3. Out-of-bounds SVC codes (<0 or >15)
.   4. Illegal combinations (e.g. Indexed with Immediate)
.   5. Undefined symbols
.   6. Duplicate symbol declarations
.   7. Unencodable Format 3 operands (exceeds PC-relative without BASE)
.   8. Malformed hexadecimal literals and constants
. ================================================================
ERRORS  START   000000
STARTUP CLEAR   W               . Diagnostic: Invalid register 'W'
        SHIFTL  A,0             . Diagnostic: Shift count 0 is below minimum 1
        SHIFTR  A,17            . Diagnostic: Shift count 17 exceeds maximum 16
        SVC     16              . Diagnostic: SVC number 16 exceeds maximum 15
        LDA     #VAL,X          . Diagnostic: Indexed with immediate not allowed
        J       @FARADDR,X      . Diagnostic: Indexed with indirect not allowed
        LDA     MISSING_VAR     . Diagnostic: Undefined symbol 'MISSING_VAR'
LABEL1  BYTE    C'ABC'
LABEL1  WORD    25              . Diagnostic: Duplicate symbol 'LABEL1'
        LDA     FAR_TARGET      . Diagnostic: Out of range for Format 3 without BASE
        BYTE    X'ABC'          . Diagnostic: Odd number of hex characters in BYTE
        LDA     =X'123'         . Diagnostic: Odd number of hex characters in literal
        RESB    3000
FAR_TARGET WORD 100
        END     STARTUP
