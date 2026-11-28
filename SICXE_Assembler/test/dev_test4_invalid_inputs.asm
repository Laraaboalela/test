. Developmental Test 4: Comprehensive Negative & Error Detection Test
ERRPROG START   0
MAIN    CLEAR   Z               . Error: Invalid register 'Z'
        SHIFTL  A,25            . Error: Shift count 25 out of range 1..16
        SVC     99              . Error: Service number 99 out of range 0..15
        LDA     #UNDEF_SYM      . Error: Undefined symbol UNDEF_SYM
        LDA     FAR_SYM         . Error: Out of range displacement without BASE
DUPLBL  BYTE    C'HELLO'
DUPLBL  WORD    10              . Error: Duplicate symbol DUPLBL
        BYTE    X'123'          . Error: Odd number of hex digits
        RESB    2500
FAR_SYM WORD    50
        END     MAIN
