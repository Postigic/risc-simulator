from __future__ import annotations
import ctypes
from instructions import TYPES, OPCODES_INV, FUNCTS_INV, decode_r, decode_i, decode_j
from memory import Memory
from alu import alu
from exceptions import CPUException

_ALU_R_OPS = ["ADD", "ADDU", "SUB", "SUBU", "AND", "OR", "NOR", "XOR", "SLT", "SLTU"]
_SHIFT_R_OPS = ["SLL", "SRL", "SRA"]

def _make_alu_r_handler(op_name):
    def handler(cpu: CPU, rs: int, rt: int, rd: int, _shamt: int):
        res, overflow = alu(op_name, cpu.registers[rs], cpu.registers[rt])

        if overflow:
            cpu.trigger_exception(cpu.CAUSE_ARITHMETIC_OVERFLOW)
        else:
            cpu.write_reg(rd, res)

    return handler

def _make_shift_r_handler(op_name):
    def handler(cpu: CPU, _rs: int, rt: int, rd: int, shamt: int):
        res, _ = alu(op_name, cpu.registers[rt], 0, shamt)
        cpu.write_reg(rd, res)

    return handler

def _r_jr(cpu: CPU, rs: int, _rt: int, _rd: int, _shamt: int):
    cpu.pc = cpu.registers[rs]

def _r_mult(cpu: CPU, rs: int, rt: int, _rd: int, _shamt: int):
    a = ctypes.c_int32(cpu.registers[rs]).value
    b = ctypes.c_int32(cpu.registers[rt]).value
    result = a * b
    cpu.hi = (result >> 32) & 0xFFFFFFFF
    cpu.lo = result & 0xFFFFFFFF

def _r_multu(cpu: CPU, rs: int, rt: int, _rd: int, _shamt: int):
    result = cpu.registers[rs] * cpu.registers[rt]
    cpu.hi = (result >> 32) & 0xFFFFFFFF
    cpu.lo = result & 0xFFFFFFFF

def _r_div(cpu: CPU, rs: int, rt: int, _rd: int, _shamt: int):
    a = ctypes.c_int32(cpu.registers[rs]).value
    b = ctypes.c_int32(cpu.registers[rt]).value

    if b == 0:
        cpu.trigger_exception(cpu.CAUSE_DIVIDE_BY_ZERO)
        return

    q = abs(a) // abs(b)

    if (a < 0) != (b < 0):
        q = -q

    r = a - q * b

    cpu.lo = q & 0xFFFFFFFF
    cpu.hi = r & 0xFFFFFFFF

def _r_divu(cpu: CPU, rs: int, rt: int, _rd: int, _shamt: int):
    divisor = cpu.registers[rt]

    if divisor == 0:
        cpu.trigger_exception(cpu.CAUSE_DIVIDE_BY_ZERO)
        return

    cpu.lo = cpu.registers[rs] // divisor
    cpu.hi = cpu.registers[rs] % divisor

def _r_mfhi(cpu: CPU, _rs: int, _rt: int, rd: int, _shamt: int):
    cpu.write_reg(rd, cpu.hi)

def _r_mflo(cpu: CPU, _rs: int, _rt: int, rd: int, _shamt: int):
    cpu.write_reg(rd, cpu.lo)

def _r_eret(cpu: CPU, _rs: int, _rt: int, _rd: int, _shamt: int):
    cpu.pc = cpu.epc
    cpu.in_exception = False

R_HANDLERS = {op: _make_alu_r_handler(op) for op in _ALU_R_OPS}
R_HANDLERS.update({op: _make_shift_r_handler(op) for op in _SHIFT_R_OPS})
R_HANDLERS.update({
    "JR": _r_jr,
    "MULT": _r_mult,
    "MULTU": _r_multu,
    "DIV": _r_div,
    "DIVU": _r_divu,
    "MFHI": _r_mfhi,
    "MFLO": _r_mflo,
    "ERET": _r_eret,
})

_ALU_I_OPS = ["ADDI", "ADDIU", "ANDI", "ORI", "XORI", "SLTI", "SLTIU"]
SIGN_EXTEND_I_OPS = ["ADDI", "ADDIU", "SLTI", "SLTIU", "LW", "SW", "BEQ", "BNE"]

def _make_alu_i_handler(op_name):
    def handler(cpu: CPU, rs: int, rt: int, imm: int):
        res, overflow = alu(op_name, cpu.registers[rs], imm)

        if overflow:
            cpu.trigger_exception(cpu.CAUSE_ARITHMETIC_OVERFLOW)
        else:
            cpu.write_reg(rt, res)

    return handler

def _i_lw(cpu: CPU, rs: int, rt: int, imm: int):
    cpu.write_reg(rt, cpu.mem_read(cpu.registers[rs] + imm))

def _i_sw(cpu: CPU, rs: int, rt: int, imm: int):
    cpu.mem_write(cpu.registers[rs] + imm, cpu.registers[rt])

def _i_lui(cpu: CPU, _rs: int, rt: int, imm: int):
    cpu.write_reg(rt, imm << 16)

def _i_push(cpu: CPU, rs: int, _rt: int, _imm: int):
    if cpu.sp - 4 < cpu.STACK_LIMIT:
        cpu.trigger_exception(cpu.CAUSE_STACK_OVERFLOW)
    else:
        cpu.sp -= 4
        cpu.mem_write(cpu.sp, cpu.registers[rs])

def _i_pop(cpu: CPU, _rs: int, rt: int, _imm: int):
    if cpu.sp >= cpu.STACK_TOP:
        cpu.trigger_exception(cpu.CAUSE_STACK_UNDERFLOW)
    else:
        cpu.write_reg(rt, cpu.mem_read(cpu.sp))
        cpu.sp += 4

def _i_beq(cpu: CPU, rs: int, rt: int, imm: int):
    if cpu.registers[rs] == cpu.registers[rt]:
        cpu.pc = cpu.pc + (imm << 2)

def _i_bne(cpu: CPU, rs: int, rt: int, imm: int):
    if cpu.registers[rs] != cpu.registers[rt]:
        cpu.pc = cpu.pc + (imm << 2)

I_HANDLERS = {op: _make_alu_i_handler(op) for op in _ALU_I_OPS}
I_HANDLERS.update({
    "LW": _i_lw,
    "SW": _i_sw,
    "LUI": _i_lui,
    "PUSH": _i_push,
    "POP": _i_pop,
    "BEQ": _i_beq,
    "BNE": _i_bne,
})

def _j_jmp(cpu: CPU, addr: int):
    cpu.pc = addr

def _j_jal(cpu: CPU, addr: int):
    cpu.write_reg(31, cpu.pc)
    cpu.pc = addr

J_HANDLERS = {"JMP": _j_jmp, "JAL": _j_jal}

class CPU:
    NUM_REGISTERS = 32
    STACK_LIMIT = 0x1000
    STACK_TOP = 0xFFFC

    EXCEPTION_HANDLER = 0x8000

    CAUSE_DIVIDE_BY_ZERO = 0x02
    CAUSE_ARITHMETIC_OVERFLOW = 0x03
    CAUSE_STACK_OVERFLOW = 0x04
    CAUSE_STACK_UNDERFLOW = 0x05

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
        self.handler_installed = False
    
    def mem_read(self, addr: int) -> int:
        return self.mem.read(addr)
    
    def mem_write(self, addr: int, value: int) -> None:
        self.mem.write(addr, value)

    def write_reg(self, rd: int, value: int) -> None:
        if rd != 0:
            self.registers[rd] = value & 0xFFFFFFFF

    def load_program(self, words: list[int], start: int = 0x0000, set_pc: bool = True) -> None:
        for i, word in enumerate(words):
            self.mem_write(start + i * 4, word)

        if start == self.EXCEPTION_HANDLER and words:
            self.handler_installed = True

        if set_pc:
            self.pc = start
    
    def fetch(self) -> int:
        if self.halted:
            raise RuntimeError("CPU is halted")
        
        instr = self.mem_read(self.pc)
        self.pc = (self.pc + 4) & 0xFFFFFFFF

        return instr
    
    def trigger_exception(self, cause: int, epc: int = None) -> None:
        if self.in_exception:
            return

        self.epc = epc if epc is not None else self.pc - 4
        self.cause = cause
        self.in_exception = True
        self.pc = self.EXCEPTION_HANDLER

        if not self.handler_installed:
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
                self.trigger_exception(e.cause, epc=self.pc)
                continue

            opcode = (instr >> 26) & 0x3F

            if opcode == 0x00:
                funct = instr & 0x3F
                operation = FUNCTS_INV[funct]
            else:
                operation = OPCODES_INV[opcode]

            if operation == "HALT":
                self.halted = True
                break

            instr_type = TYPES[operation]

            try:
                if instr_type == "R":
                    _, rs, rt, rd, shamt, _ = decode_r(instr)
                    R_HANDLERS[operation](self, rs, rt, rd, shamt)
                elif instr_type == "I":
                    _, rs, rt, imm = decode_i(instr)
                    if operation in SIGN_EXTEND_I_OPS:
                        imm = imm if imm < 0x8000 else imm - 0x10000
                    I_HANDLERS[operation](self, rs, rt, imm)
                else:
                    _, addr = decode_j(instr)
                    J_HANDLERS[operation](self, addr)
            except CPUException as e:
                self.trigger_exception(e.cause, epc=self.pc - 4)
  
if __name__ == "__main__":
    cpu = CPU()

    cpu.mem_write(0x0010, 0x1234)
    cpu.mem_write(0x0014, 0x5678)

    cpu.dump()
    cpu.dump_memory(0x0010, length=4)
