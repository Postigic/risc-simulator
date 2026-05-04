from cpu import CPU
from assembler import assemble

# too lazy to change this placeholder code, remind future me to do this
with open(r"programs\factorial.asm") as f:
    words = assemble(f.read())

cpu = CPU()
cpu.load_program(words)
cpu.execute()
cpu.dump()
