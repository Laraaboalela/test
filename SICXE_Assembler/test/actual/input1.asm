. ================================================================
. Actual Test 1: Full-Featured SIC/XE Assembly Program
. Covers: Formats 1, 2, 3, 4, Immediate (#), Indirect (@),
.         Indexed (,X), PC-Relative, Base-Relative, BYTE, WORD,
.         RESB, RESW, Literals, LTORG, and END entry point.
. ================================================================
SYSTEM  START   001000
STARTUP CLEAR   A
        CLEAR   X
        CLEAR   S
        CLEAR   T
        +LDB    #TABLE          . Format 4 immediate base address
        BASE    TABLE           . Inform assembler of BASE register value
        LDA     #10             . Immediate numeric addressing
        STA     COUNT
        LDCH    =C'EOF'         . Character literal
        STCH    BUFBYTE
        NORM                    . Format 1 instruction
        FIX                     . Format 1 instruction
LOOP    COMP    COUNT
        JEQ     DONE            . PC-relative jump
        ADDR    S,A             . Format 2 register arithmetic
        SHIFTL  A,4             . Format 2 shift (count 4 encoded as 3)
        SVC     2               . Format 2 supervisor call
        +JSUB   READSUB         . Format 4 subroutine call (generates M record)
        TIXR    T               . Format 2 register comparison
        JLT     LOOP            . PC-relative backward branch
DONE    LDA     TABLE           . Base-relative reference to TABLE
        +LDA    FARLOC          . Format 4 absolute memory reference
        J       @RETADDR        . Indirect jump
        LTORG                   . Literal pool allocation
READSUB LDCH    BUFFER,X        . Simple indexed addressing
        RSUB                    . Format 3 return (encodes as 4F0000)
COUNT   WORD    0
BUFBYTE BYTE    X'00'
RETADDR WORD    STARTUP
BUFFER  RESB    10
        RESB    2500            . Distance to push TABLE out of PC-relative reach
TABLE   BYTE    C'SICXE_TABLE_DATA'
FARLOC  WORD    12345
        END     STARTUP
