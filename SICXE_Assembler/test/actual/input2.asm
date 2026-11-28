. ================================================================
. Actual Test 2: Boundary and Edge-Case Assembler Testing
. Covers: Max/min PC-relative displacement (-2048 to +2047),
.         Max Base-relative displacement (+4095),
.         Format 2 boundary arguments (SHIFTL 1 & 16, SVC 0 & 15),
.         Standard RSUB and Format 4 +RSUB,
.         Negative values in WORD, and Literal deduplication.
. ================================================================
BOUNDS  START   002000
ENTRY   CLEAR   A
        SHIFTL  A,1             . Min shift count: 1 encoded as 0
        SHIFTR  A,16            . Max shift count: 16 encoded as 15
        SVC     0               . Min service number: 0
        SVC     15              . Max service number: 15
        RSUB                    . Format 3 return: 4F0000
        +RSUB                   . Format 4 return: 4F100000
        LDA     #0              . Immediate zero
        LDA     #4095           . Max 12-bit unsigned immediate value
        +LDA    #1048575        . Format 4 max 20-bit immediate value
        LDB     #BASEANCH
        BASE    BASEANCH
        LDA     MAXBASE         . Base-relative displacement (+4095)
        NOBASE
        LDA     =C'TEST'        . First literal reference
        LDA     =C'TEST'        . Duplicate literal (must reuse address)
        LDA     =X'00FF'        . Hex literal
        LTORG
NEGVAL1 WORD    -1              . Negative word (-1 encoded as FFFFFF)
NEGVAL2 WORD    -8388608        . Minimum 24-bit signed integer (800000)
BASEANCH RESB   1
        RESB    4094            . Space to make MAXBASE offset exactly 4095 from BASEANCH
MAXBASE  BYTE    X'EE'
        END     ENTRY
