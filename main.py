from pathlib import Path
from cpu import CPU
from assembler import assemble

PROGRAM_PATH = Path(__file__).parent / "programs" / "testt.asm"
HANDLER_PATH = Path(__file__).parent / "programs" / "test_handler.asm"
 
with open(PROGRAM_PATH) as f:
    program = assemble(f.read())

with open(HANDLER_PATH) as f:
    handler = assemble(f.read())

cpu = CPU()
cpu.load_program(program)
cpu.load_program(handler, start=0x8000, set_pc=False)
cpu.execute()
cpu.dump()
