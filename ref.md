# Instruction Set Reference

## Registers

| Register | Description |
| ---------- | ------------- |
| `R0` | Hardwired to 0 — writes are ignored |
| `R1–R30` | General purpose |
| `R31` | Link register — written by `JAL` |
| `HI`, `LO` | Written by `MULT`/`MULTU`/`DIV`/`DIVU`, read by `MFHI`/`MFLO` |
| `SP` | Stack pointer — dedicated register, separate from `R0–R31` |

## Immediates

- 16-bit field (`0x0000`–`0xFFFF`), interpreted as signed or unsigned depending on the instruction.
- **Sign-extended** for: `ADDI`, `ADDIU`, `SLTI`, `SLTIU`, `LW`, `SW`, `BEQ`, `BNE`
- **Zero-extended** for: `ANDI`, `ORI`, `XORI`, `LUI`
- Immediates are always encoded as raw 16-bit values by the assembler. Sign/zero extension happens at runtime in the CPU

To load a 32-bit constant, use `LUI` + `ORI`:

~~~asm
LUI  R1, 0xABCD     ; R1 = 0xABCD0000
ORI  R1, R1, 0xEF12 ; R1 = 0xABCDEF12
~~~

## Memory Specification

- Byte-addressed, 64KB total (`0x0000`–`0xFFFF`)
- Only 32-bit word-aligned accesses are supported (`LW`/`SW`)
- Unaligned access raises `CAUSE_UNALIGNED_ACCESS`
- Exception handler address: `0x8000`

## PC Behaviour

- Increments by 4 after every fetch, before execution
- Branch/jump targets are resolved after increment
- `BEQ`/`BNE` offsets are PC-relative, encoded as signed word offsets

## Stack

- `PUSH` decrements SP by 4, then writes
- `POP` reads, then increments SP by 4
- `PUSH` raises `CAUSE_STACK_OVERFLOW` if SP is below `STACK_LIMIT` before decrement

## Exceptions

If multiple exceptions occur during execution of a single instruction, the exception with the lowest cause code takes priority.

| Cause | Constant | Description |
| ------- | ---------- | ------------- |
| `0x01` | `CAUSE_UNALIGNED_ACCESS` | `LW`/`SW` on non-word-aligned address |
| `0x02` | `CAUSE_DIVIDE_BY_ZERO` | `DIV`/`DIVU` when divisor is zero |
| `0x03` | `CAUSE_ARITHMETIC_OVERFLOW` | `ADD`/`ADDI`/`SUB` trap on signed overflow |
| `0x04` | `CAUSE_STACK_OVERFLOW` | `PUSH` when SP < `STACK_LIMIT` |

On unhandled exception: logs cause and EPC, then halts. A custom handler can be loaded at `0x8000`.

## Comments

Lines starting with `;` are ignored by the assembler.

---

## Arithmetic

| Instruction | Operation | Notes |
| ------------- | ----------- | ------- |
| `ADD rd, rs, rt` | `rd = rs + rt` | Signed, traps on overflow |
| `ADDU rd, rs, rt` | `rd = rs + rt` | Unsigned, no trap |
| `SUB rd, rs, rt` | `rd = rs - rt` | Signed, traps on overflow |
| `SUBU rd, rs, rt` | `rd = rs - rt` | Unsigned, no trap |
| `ADDI rt, rs, imm` | `rt = rs + imm` | Signed, traps on overflow |
| `ADDIU rt, rs, imm` | `rt = rs + imm` | Unsigned, no trap |
| `MULT rs, rt` | `HI:LO = rs * rt` | Signed |
| `MULTU rs, rt` | `HI:LO = rs * rt` | Unsigned |
| `DIV rs, rt` | `LO = rs / rt, HI = rs % rt` | Signed, raises on zero divisor |
| `DIVU rs, rt` | `LO = rs / rt, HI = rs % rt` | Unsigned, raises on zero divisor |
| `MFHI rd` | `rd = HI` | |
| `MFLO rd` | `rd = LO` | |

## Logical

| Instruction | Operation | Notes |
| ------------- | ----------- | ------- |
| `AND rd, rs, rt` | `rd = rs & rt` | |
| `OR rd, rs, rt` | `rd = rs \| rt` | |
| `NOR rd, rs, rt` | `rd = ~(rs \| rt)` | |
| `XOR rd, rs, rt` | `rd = rs ^ rt` | |
| `ANDI rt, rs, imm` | `rt = rs & imm` | Zero-extended |
| `ORI rt, rs, imm` | `rt = rs \| imm` | Zero-extended |
| `XORI rt, rs, imm` | `rt = rs ^ imm` | Zero-extended |

## Comparison

| Instruction | Operation | Notes |
| ------------- | ----------- | ------- |
| `SLT rd, rs, rt` | `rd = (rs < rt) ? 1 : 0` | Signed |
| `SLTU rd, rs, rt` | `rd = (rs < rt) ? 1 : 0` | Unsigned |
| `SLTI rt, rs, imm` | `rt = (rs < imm) ? 1 : 0` | Signed, sign-extended imm |
| `SLTIU rt, rs, imm` | `rt = (rs < imm) ? 1 : 0` | Unsigned compare, sign-extended imm |

## Shift

| Instruction | Operation | Notes |
| ------------- | ----------- | ------- |
| `SLL rd, rt, shamt` | `rd = rt << shamt` | Logical, zero-fills |
| `SRL rd, rt, shamt` | `rd = rt >> shamt` | Logical, zero-fills |
| `SRA rd, rt, shamt` | `rd = rt >> shamt` | Arithmetic, sign-fills |

## Memory

| Instruction | Operation | Notes |
| ------------- | ----------- | ------- |
| `LUI rt, imm` | `rt = imm << 16` | Zero-extended |
| `LW rt, rs, imm` | `rt = mem[rs + imm]` | Sign-extended offset |
| `SW rt, rs, imm` | `mem[rs + imm] = rt` | Sign-extended offset |
| `PUSH rs` | `sp -= 4; mem[sp] = rs` | Raises on stack overflow |
| `POP rt` | `rt = mem[sp]; sp += 4` | |

## Branch / Jump

| Instruction | Operation | Notes |
| ------------- | ----------- | ------- |
| `BEQ rs, rt, label` | `if rs == rt, PC += offset` | PC-relative |
| `BNE rs, rt, label` | `if rs != rt, PC += offset` | PC-relative |
| `JMP label` | `PC = label` | Absolute |
| `JAL label` | `R31 = PC + 4, PC = label` | Absolute |
| `JR rs` | `PC = rs` | |

## Other

| Instruction | Operation |
| ------------- | ----------- |
| `HALT` | Halt execution |
