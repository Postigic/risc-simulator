TYPES = {
    "ADD": "R",
    "ADDU": "R",
    "SUB": "R",
    "SUBU": "R",
    "AND": "R",
    "OR": "R",
    "NOR": "R",
    "XOR": "R",
    "SLT": "R",
    "SLTU": "R",
    "MULT": "R",
    "MULTU": "R",
    "DIV": "R",
    "DIVU": "R",
    "MFHI": "R",
    "MFLO": "R",
    "SLL": "R",
    "SRL": "R",
    "SRA": "R",
    "ADDI": "I",
    "ADDIU": "I",
    "ANDI": "I",
    "ORI": "I",
    "XORI": "I",
    "SLTI": "I",
    "SLTIU": "I",
    "LW": "I",
    "SW": "I",
    "LUI": "I",
    "PUSH": "I",
    "POP": "I",
    "JMP": "J",
    "BEQ": "I",
    "BNE": "I",
    "JAL": "J",
    "JR": "R",
    "ERET": "R",
    "HALT": "R"
}

OPCODES = {
    "JMP": 0x02,
    "JAL": 0x03,
    "BEQ": 0x04,
    "BNE": 0x05,
    "ADDI": 0x08,
    "ADDIU": 0x09,
    "SLTI": 0x0A,
    "SLTIU": 0x0B,
    "ANDI": 0x0C,
    "ORI": 0x0D,
    "XORI": 0x0E,
    "LUI": 0x0F,
    "LW": 0x23,
    "SW": 0x2B,
    "PUSH": 0x38,
    "POP": 0x39
}

FUNCTS = {
    "SLL": 0x00,
    "SRL": 0x02,
    "SRA": 0x03,
    "JR": 0x08,
    "MULT": 0x18,
    "MULTU": 0x19,
    "DIV": 0x1A,
    "DIVU": 0x1B,
    "MFHI": 0x10,
    "MFLO": 0x12,
    "ADD": 0x20,
    "ADDU": 0x21,
    "SUB": 0x22,
    "SUBU": 0x23,
    "AND": 0x24,
    "OR": 0x25,
    "XOR": 0x26,
    "NOR": 0x27,
    "SLT": 0x2A,
    "SLTU": 0x2B,
    "ERET": 0x3E,
    "HALT": 0x3F
}

OPCODES_INV = {v: k for k, v in OPCODES.items()}
FUNCTS_INV = {v: k for k, v in FUNCTS.items()}

def encode_r(opcode, rs, rt, rd, shamt=0, funct=0):
    return (opcode << 26) | (rs << 21) | (rt << 16) | (rd << 11) | (shamt << 6) | funct

def encode_i(opcode, rs, rt, imm):
    return (opcode << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)

def encode_j(opcode, addr):
    return (opcode << 26) | addr

def decode_r(instr):
    opcode, rs, rt, rd, shamt, funct = (instr >> 26) & 0x3F, (instr >> 21) & 0x1F, (instr >> 16) & 0x1F, (instr >> 11) & 0x1F, (instr >> 6) & 0x1F, instr & 0x3F

    return (opcode, rs, rt, rd, shamt, funct)

def decode_i(instr):
    opcode, rs, rt, imm = (instr >> 26) & 0x3F, (instr >> 21) & 0x1F, (instr >> 16) & 0x1F, instr & 0xFFFF

    return (opcode, rs, rt, imm)

def decode_j(instr):
    opcode, addr = (instr >> 26) & 0x3F, instr & 0x3FFFFFF

    return (opcode, addr)
