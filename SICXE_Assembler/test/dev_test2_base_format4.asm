. Developmental Test 2: Base-relative, Format 4, Indirect & Indexed
BASEPRG START   1000
FIRST   CLEAR   X
        +LDB    #DATATBL
        BASE    DATATBL
        LDA     FARVAR
        LDCH    DATATBL,X
        J       @RETADDR
        +LDA    FARVAR
        NOBASE
FARVAR  WORD    9999
RETADDR WORD    FIRST
        RESB    2500
DATATBL BYTE    C'SICXE DATA'
        END     FIRST
