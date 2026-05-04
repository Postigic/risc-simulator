ORI R4, R0, 5
ORI R5, R0, 1
JAL factorial
HALT

factorial:
    SLT R6, R5, R4
    BEQ R6, R0, base
    PUSH R31
    PUSH R4
    SUB R4, R4, R5
    JAL factorial
    POP R7
    POP R31
    MULT R7, R4
    MFLO R4
    JR R31
base:
    ORI R4, R0, 1
    JR R31
