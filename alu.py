import ctypes

def alu(op, a, b, shamt=0):
    res = 0
    overflow = False

    if op in ["ADD", "ADDI"]:
        res = a + b
        overflow = not (-0x80000000 <= ctypes.c_int32(a).value + ctypes.c_int32(b).value <= 0x7FFFFFFF)
    elif op in ["ADDU", "ADDIU"]:
        res = a + b
    elif op == "SUB":
        res = a - b
        overflow = not (-0x80000000 <= ctypes.c_int32(a).value - ctypes.c_int32(b).value <= 0x7FFFFFFF)
    elif op == "SUBU":
        res = a - b
    elif op in ["AND", "ANDI"]:
        res = a & b
    elif op in ["OR", "ORI"]:
        res = a | b
    elif op == "NOR":
        res = ~(a | b)
    elif op in ["XOR", "XORI"]:
        res = a ^ b
    elif op in ["SLT", "SLTI"]:
        a_signed = ctypes.c_int32(a).value
        b_signed = ctypes.c_int32(b).value
        res = 1 if a_signed < b_signed else 0
    elif op in ["SLTU", "SLTIU"]:
        res = 1 if a < b else 0
    elif op == "SLL":
        res = a << shamt
    elif op == "SRL":
        res = a >> shamt
    elif op == "SRA":
        res = ctypes.c_int32(a).value >> shamt

    return (res & 0xFFFFFFFF, overflow)

if __name__ == "__main__":
    assert alu("ADD", 4294967295, 1) == 0
    assert alu("SUB", 0, 1) == 4294967295
    assert alu("AND", 0, 1) == 0
    assert alu("OR",  0, 1) == 1
    assert alu("NOR", 0, 1) == 4294967294
    assert alu("XOR", 0, 1) == 1
    assert alu("SLT", 0, 1) == 1
    assert alu("SLT", 1, 0) == 0
    assert alu("SLT", 0xFFFFFFFF, 0) == 1
    assert alu("SLTU", 0xFFFFFFFF, 0) == 0
    assert alu("SLL", 1, 0, shamt=4) == 16
    assert alu("SRL", 16, 0, shamt=4) == 1
    assert alu("SRA", 0x80000000, 0, shamt=1) == 0xC0000000
    assert alu("ADDI", 5, 3) == 8
    assert alu("ANDI", 0xFF, 0x0F) == 0x0F
    assert alu("ORI",  0xF0, 0x0F) == 0xFF
    assert alu("XORI", 0xFF, 0x0F) == 0xF0
    assert alu("SLTI", 0xFFFFFFFF, 0) == 1
    assert alu("SLTIU", 0xFFFFFFFF, 0) == 0

    print("All checks passed.")
