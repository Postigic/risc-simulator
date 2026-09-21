from instructions import TYPES, OPCODES, FUNCTS, encode_r, encode_i, encode_j

OPERAND_COUNTS = {
    "ADD": 3,
    "ADDU": 3,
    "SUB": 3,
    "SUBU": 3,
    "AND": 3,
    "OR": 3,
    "NOR": 3,
    "XOR": 3,
    "SLT": 3,
    "SLTU": 3,
    "SLL": 3,
    "SRL": 3,
    "SRA": 3,

    "MULT": 2,
    "MULTU": 2,
    "DIV": 2,
    "DIVU": 2,

    "MFHI": 1,
    "MFLO": 1,
    "JR": 1,

    "ERET": 0,
    "HALT": 0,

    "ADDI": 3,
    "ADDIU": 3,
    "ANDI": 3,
    "ORI": 3,
    "XORI": 3,
    "SLTI": 3,
    "SLTIU": 3,

    "LW": 3,
    "SW": 3,
    "LUI": 2,
    "PUSH": 1,
    "POP": 1,
    "BEQ": 3,
    "BNE": 3,

    "JMP": 1,
    "JAL": 1,
}

def parse_line(line: str) -> list:
    return line.replace(",", "").split()

def parse_imm(token: str) -> int:
    imm = int(token, 0)

    if not (-0x8000 <= imm <= 0xFFFF):
        raise ValueError(f"immediate {imm} out of 16-bit range")
    
    return imm

def parse_shamt(token: str) -> int:
    shamt = int(token, 0)

    if not (0 <= shamt <= 31):
        raise ValueError(f"shift amount {shamt} out of range (0-31)")

    return shamt

def parse_addr(token: str, labels: dict) -> int:
    addr = labels[token] if token in labels else int(token, 0)

    if not (0 <= addr <= 0xFFFF):
        raise ValueError(f"address {token!r} out of range (0x0000-0xFFFF)")
    
    return addr

def extract_register(token: str) -> int:
    if token[0] != "R":
        raise ValueError(f"invalid register {token}")

    reg = int(token[1:])

    if not (0 <= reg <= 31):
        raise ValueError(f"register {token} out of range (R0-R31)")

    return reg

def first_pass(lines: list) -> dict:
    labels = {}
    curr_adr = 0x0000

    for line_num, line in enumerate(lines, 1):
        line = line.strip()

        if not line or line.startswith(";"):
            continue

        if line.endswith(":"):
            label = line[:-1]

            if not label:
                raise ValueError(f"line {line_num}: empty label {line!r}")
            if " " in label:
                raise ValueError(f"line {line_num}: label contains a space {line!r}")
            if label in labels:
                raise ValueError(f"line {line_num}: duplicate label {label!r}")

            labels[label] = curr_adr
            continue
        
        curr_adr += 4

    return labels

def second_pass(lines: list, labels: dict) -> list:
    program = []
    curr_adr = 0x0000

    for line_num, line in enumerate(lines, 1):
        line = line.strip()

        if not line or line.startswith(";") or line.endswith(":"):
            continue

        tokens = parse_line(line)
        operation = tokens[0]

        if operation not in TYPES:
            raise ValueError(f"line {line_num}: unknown operation {operation!r} — if this is a label, it must be alone on its own line")

        instr_type = TYPES[operation]

        expected = OPERAND_COUNTS[operation]
        got = len(tokens) - 1

        if got != expected:
            raise ValueError(f"line {line_num}: expected {expected} operands, got {got}")

        # i just made some BULLSHIT!
        if instr_type == "R":
            opcode = 0x00
            funct = FUNCTS[operation]
        else:
            opcode = OPCODES[operation]

        if instr_type == "R":
            if operation in ("ERET", "HALT"):
                program.append(encode_r(opcode, 0, 0, 0, 0, funct))
            elif operation == "JR":
                rs = extract_register(tokens[1])
                program.append(encode_r(opcode, rs, 0, 0, 0, funct))
            elif operation in ["SLL", "SRL", "SRA"]:
                rd, rt, shamt = extract_register(tokens[1]), extract_register(tokens[2]), parse_shamt(tokens[3])
                program.append(encode_r(opcode, 0, rt, rd, shamt, funct))
            elif operation in ["MULT", "MULTU", "DIV", "DIVU"]:
                rs, rt = extract_register(tokens[1]), extract_register(tokens[2])
                program.append(encode_r(opcode, rs, rt, 0, 0, funct))
            elif operation in ["MFHI", "MFLO"]:
                rd = extract_register(tokens[1])
                program.append(encode_r(opcode, 0, 0, rd, 0, funct))
            else:
                rd, rs, rt = extract_register(tokens[1]), extract_register(tokens[2]), extract_register(tokens[3])
                program.append(encode_r(opcode, rs, rt, rd, 0, funct))
        
        elif instr_type == "I":
            if operation == "LUI":
                rt, imm = extract_register(tokens[1]), parse_imm(tokens[2])
                program.append(encode_i(opcode, 0, rt, imm))
            elif operation in ["LW", "SW"]:
                rt, rs, imm = extract_register(tokens[1]), extract_register(tokens[2]), parse_imm(tokens[3])
                program.append(encode_i(opcode, rs, rt, imm))
            elif operation == "PUSH":
                rs = extract_register(tokens[1])
                program.append(encode_i(opcode, rs, 0, 0))
            elif operation == "POP":
                rt = extract_register(tokens[1])
                program.append(encode_i(opcode, 0, rt, 0))
            elif operation in ["BEQ", "BNE"]:
                rs, rt = extract_register(tokens[1]), extract_register(tokens[2])
                offset = (labels[tokens[3]] - (curr_adr + 4)) >> 2
                program.append(encode_i(opcode, rs, rt, offset & 0xFFFF))
            else:
                rt, rs, imm = extract_register(tokens[1]), extract_register(tokens[2]), parse_imm(tokens[3])
                program.append(encode_i(opcode, rs, rt, imm))
        
        else:
            addr = parse_addr(tokens[1], labels)
            program.append(encode_j(opcode, addr))

        curr_adr += 4

    return program

def assemble(source: str) -> list:
    lines = source.splitlines()
    labels = first_pass(lines)
    
    return second_pass(lines, labels)
