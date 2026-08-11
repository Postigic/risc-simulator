from instructions import TYPES, OPCODES, FUNCTS, encode_r, encode_i, encode_j

def parse_line(line: str) -> list:
    return line.replace(",", "").split()

def parse_imm(token: str) -> int:
    imm = int(token, 0)

    if not (-0x8000 <= imm <= 0xFFFF):
        raise ValueError(f"Immediate {imm} out of 16-bit range")
    
    return imm

def extract_register(token: str) -> int:
    return int(token[1:])

def first_pass(lines: list) -> dict:
    labels = {}
    curr_adr = 0x0000

    for line in lines:
        line = line.strip()

        if not line or line.startswith(";"):
            continue

        if line.endswith(":"):
            labels[line[:-1]] = curr_adr
            continue
        
        curr_adr += 4

    return labels

def second_pass(lines: list, labels: dict) -> list:
    program = []
    curr_adr = 0x0000

    for line in lines:
        line = line.strip()

        if not line or line.startswith(";") or line.endswith(":"):
            continue

        tokens = parse_line(line)
        operation = tokens[0]
        instr_type = TYPES[operation]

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
                rd, rt, shamt = extract_register(tokens[1]), extract_register(tokens[2]), int(tokens[3], 0)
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
            addr = labels[tokens[1]] if tokens[1] in labels else int(tokens[1], 0)
            program.append(encode_j(opcode, addr))

        curr_adr += 4

    return program

def assemble(source: str) -> list:
    lines = source.splitlines()
    labels = first_pass(lines)
    
    return second_pass(lines, labels)
