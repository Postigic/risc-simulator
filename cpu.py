import ctypes
from instructions import TYPES, OPCODES_INV, FUNCTS_INV, decode_r, decode_i, decode_j
from memory import Memory
from alu import alu
from exceptions import CPUException

class CPU:
    NUM_REGISTERS = 32
    STACK_LIMIT = 0x1000

    EXCEPTION_HANDLER = 0x8000

    CAUSE_DIVIDE_BY_ZERO = 0x02
    CAUSE_ARITHMETIC_OVERFLOW = 0x03
    CAUSE_STACK_OVERFLOW = 0x04

    def __init__(self):
        self.registers = [0] * self.NUM_REGISTERS
        self.pc = 0x00000000
        self.sp = 0xFFFC
        self.mem = Memory()
        self.hi = 0
        self.lo = 0
        self.epc = 0
        self.cause = 0
        self.in_exception = False
        self.halted = False
    
    def mem_read(self, addr: int) -> int:
        return self.mem.read(addr)
    
    def mem_write(self, addr: int, value: int) -> None:
        self.mem.write(addr, value)

    def write_reg(self, rd: int, value: int) -> None:
        if rd != 0:
            self.registers[rd] = value & 0xFFFFFFFF

    def load_program(self, words: list[int], start: int = 0x0000) -> None:
        for i, word in enumerate(words):
            self.mem_write(start + i * 4, word)
        
        self.pc = start
    
    def fetch(self) -> int:
        if self.halted:
            raise RuntimeError("CPU is halted")
        
        instr = self.mem_read(self.pc)
        self.pc = (self.pc + 4) & 0xFFFFFFFF

        return instr
    
    def trigger_exception(self, cause: int) -> None:
        if self.in_exception:
            return

        self.epc = self.pc - 4
        self.cause = cause
        self.in_exception = True
        self.pc = self.EXCEPTION_HANDLER

        if self.mem_read(self.EXCEPTION_HANDLER) == 0:
            print(f"Unhandled exception: cause={cause:#04x} epc={self.epc:#010x}")
            self.halted = True

    def dump(self) -> None:
        print("=" * 40)
        print("REGISTERS")

        for i, v in enumerate(self.registers):
            print(f"    {'R'+str(i):>4} = {v:#010x} ({v:>10d})")
        
        print(f"PC = {self.pc:#010x}")
        print(f"SP = {self.sp:#010x}")
        print(f"HI = {self.hi:#010x}  LO = {self.lo:#010x}")
        print(f"CAUSE = {self.cause:#010x}  EPC = {self.epc:#010x}")
        print(f"IN EXCEPTION = {self.in_exception}")
        print(f"HALTED = {self.halted}")
        print("=" * 40)

    def dump_memory(self, start: int, length: int = 16) -> None:
        self.mem.dump(start, length)

    def execute(self) -> None:
        while True:
            if self.halted:
                break
            
            try:
                instr = self.fetch()
            except CPUException as e:
                self.trigger_exception(e.cause)

            opcode = (instr >> 26) & 0x3F

            if opcode == 0x00:
                funct = instr & 0x3F
                operation = FUNCTS_INV[funct]
            else:
                operation = OPCODES_INV[opcode]

            if operation == "HALT":
                self.halted = True
                break
            
            # if statement hell
            if TYPES[operation] == "R":
                _, rs, rt, rd, shamt, _ = decode_r(instr)

                if operation == "JR":
                    self.pc = self.registers[rs]
                elif operation == "MULT":
                    a = ctypes.c_int32(self.registers[rs]).value
                    b = ctypes.c_int32(self.registers[rt]).value
                    result = a * b
                    self.hi = (result >> 32) & 0xFFFFFFFF
                    self.lo = result & 0xFFFFFFFF
                elif operation == "MULTU":
                    result = self.registers[rs] * self.registers[rt]
                    self.hi = (result >> 32) & 0xFFFFFFFF
                    self.lo = result & 0xFFFFFFFF
                elif operation == "DIV":
                    a = ctypes.c_int32(self.registers[rs]).value
                    b = ctypes.c_int32(self.registers[rt]).value
                    if b == 0:
                        self.trigger_exception(self.CAUSE_DIVIDE_BY_ZERO)
                        continue
                    self.lo = (a // b) & 0xFFFFFFFF
                    self.hi = (a % b) & 0xFFFFFFFF
                elif operation == "DIVU":
                    divisor = self.registers[rt]
                    if divisor == 0:
                        self.trigger_exception(self.CAUSE_DIVIDE_BY_ZERO)
                        continue
                    self.lo = self.registers[rs] // divisor
                    self.hi = self.registers[rs] % divisor
                elif operation == "MFHI":
                    self.write_reg(rd, self.hi)
                elif operation == "MFLO":
                    self.write_reg(rd, self.lo)
                elif operation in ["SLL", "SRL", "SRA"]:
                    res, _ = alu(operation, self.registers[rt], 0, shamt)
                    self.write_reg(rd, res)
                else:
                    res, overflow = alu(operation, self.registers[rs], self.registers[rt], shamt)

                    if overflow:
                        self.trigger_exception(self.CAUSE_ARITHMETIC_OVERFLOW)
                    else:
                        self.write_reg(rd, res)
            
            elif TYPES[operation] == "I":
                _, rs, rt, imm = decode_i(instr)

                if operation in ["ADDI", "ADDIU", "SLTI", "SLTIU", "LW", "SW", "BEQ", "BNE"]:
                    imm = imm if imm < 0x8000 else imm - 0x10000

                if operation == "LW":
                    self.write_reg(rt, self.mem_read(self.registers[rs] + imm))
                elif operation == "SW":
                    self.mem_write(self.registers[rs] + imm, self.registers[rt])
                elif operation == "LUI":
                    self.write_reg(rt, imm << 16)
                elif operation == "PUSH":
                    if self.sp < self.STACK_LIMIT:
                        self.trigger_exception(self.CAUSE_STACK_OVERFLOW)
                    else:
                        self.sp -= 4
                        self.mem_write(self.sp, self.registers[rs])
                elif operation == "POP":
                    self.write_reg(rt, self.mem_read(self.sp))
                    self.sp += 4
                elif operation == "BEQ":
                    if self.registers[rs] == self.registers[rt]:
                        self.pc = self.pc + (imm << 2)
                elif operation == "BNE":
                    if self.registers[rs] != self.registers[rt]:
                        self.pc = self.pc + (imm << 2)
                else:
                    res, overflow = alu(operation, self.registers[rs], imm)

                    if overflow:
                        self.trigger_exception(self.CAUSE_ARITHMETIC_OVERFLOW)
                    else:
                        self.write_reg(rt, res)
            
            else:
                _, addr = decode_j(instr)

                if operation == "JMP":
                    self.pc = addr
                elif operation == "JAL":
                    self.write_reg(31, self.pc)
                    self.pc = addr

if __name__ == "__main__":
    cpu = CPU()

    cpu.mem_write(0x0010, 0x1234)
    cpu.mem_write(0x0014, 0x5678)

    cpu.dump()
    cpu.dump_memory(0x0010, length=4)

    assert cpu.mem_read(0x0010) == 0x1234
    assert cpu.mem_read(0x0014) == 0x5678

    cpu.write_reg(0, 0xDEADBEEF)
    assert cpu.registers[0] == 0, "R0 should be hardwired to 0"

    print("\nAll checks passed.")
