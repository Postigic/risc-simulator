ADDI R1, R0, 5
ADDI R2, R0, 1

loop:
    BEQ R1, R0, end
    MULT R2, R1
    MFLO R2
    ADDI R1, R1, -1
    JMP loop
end:
    HALT
