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
        res = 1 if (a & 0xFFFFFFFF) < (b & 0xFFFFFFFF) else 0
    elif op == "SLL":
        res = a << shamt
    elif op == "SRL":
        res = a >> shamt
    elif op == "SRA":
        res = ctypes.c_int32(a).value >> shamt

    return (res & 0xFFFFFFFF, overflow)
