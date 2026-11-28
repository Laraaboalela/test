. Developmental Test 3: Literals, Deduplication, and LTORG
LITPROG START   0
BEGIN   LDA     =C'EOF'
        LDB     =X'05'
        STA     TEMP
        LTORG
        LDA     =C'EOF'
        LDS     =X'05'
        LDT     =C'NEW'
TEMP    RESW    1
        END     BEGIN
