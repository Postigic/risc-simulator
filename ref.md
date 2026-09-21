# Instruction Set Reference

## Registers

| Register | Description |
| ---------- | ------------- |
| `R0` | Hardwired to 0 — writes are ignored |
| `R1–R30` | General purpose |
| `R31` | Link register — written by `JAL` |
| `HI`, `LO` | Written by `MULT`/`MULTU`/`DIV`/`DIVU`, read by `MFHI`/`MFLO` |
| `SP` | Stack pointer — dedicated register, separate from `R0–R31` |
| `EPC` | Faulting-instruction address, set on exception entry, read by `ERET` |
| `CAUSE` | Exception cause code, set on exception entry |

## Instruction Formats

All instructions are 32 bits wide.

### R-type

| Field | Bits | Width |
| ------- | ------ | ------- |
| `opcode` | 31:26 | 6 |
| `rs` | 25:21 | 5 |
| `rt` | 20:16 | 5 |
| `rd` | 15:11 | 5 |
| `shamt` | 10:6 | 5 |
| `funct` | 5:0 | 6 |

`opcode` is always `0x00`; the operation is selected by `funct`.

### I-type

| Field | Bits | Width |
| ------- | ------ | ------- |
| `opcode` | 31:26 | 6 |
| `rs` | 25:21 | 5 |
| `rt` | 20:16 | 5 |
| `imm` | 15:0 | 16 |

### J-type

| Field | Bits | Width |
| ------- | ------ | ------- |
| `opcode` | 31:26 | 6 |
| `addr` | 25:0 | 26 |

`addr` is a 26-bit field, but the memory space is only 16 bits (64KB) — the upper 10 bits are always zero in practice.

## Immediates

- 16-bit field (`0x0000`–`0xFFFF`), interpreted as signed or unsigned depending on the instruction.
- **Sign-extended** for: `ADDI`, `ADDIU`, `SLTI`, `SLTIU`, `LW`, `SW`, `BEQ`, `BNE`
- **Zero-extended** for: `ANDI`, `ORI`, `XORI`, `LUI`
- Immediates are always encoded as raw 16-bit values by the assembler. Sign/zero extension happens at runtime in the CPU.
- Negative immediates (e.g. `ADDI R1, R1, -1`) are valid — the parser accepts `-0x8000`–`0xFFFF` — and are masked to 16 bits (`imm & 0xFFFF`) during encoding so the sign bit doesn't corrupt the rest of the instruction word.

To load a 32-bit constant, use `LUI` + `ORI`:

~~~asm
LUI  R1, 0xABCD     ; R1 = 0xABCD0000
ORI  R1, R1, 0xEF12 ; R1 = 0xABCDEF12
~~~

## Memory Specification

- Byte-addressed, 64KB total (`0x0000`–`0xFFFF`)
- Only 32-bit word-aligned accesses are supported (`LW`/`SW`, and instruction fetch)
- Unaligned access raises `CAUSE_UNALIGNED_ACCESS`
- Exception handler address: `0x8000`

## PC Behaviour

- Increments by 4 after every fetch, before execution
- Branch/jump targets are resolved after increment
- `BEQ`/`BNE` offsets are PC-relative, encoded as signed word offsets

## Stack

| Constant | Value | Meaning |
| ---------- | ------- | --------- |
| `STACK_TOP` | `0xFFFC` | Initial `SP`. Nothing is on the stack at or above this address. |
| `STACK_LIMIT` | `0x1000` | Lowest address the stack is allowed to grow into. |

- `PUSH` decrements `SP` by 4, then writes
- `POP` reads, then increments `SP` by 4
- `PUSH` raises `CAUSE_STACK_OVERFLOW` if `SP < STACK_LIMIT` **before** decrementing
- `POP` raises `CAUSE_STACK_UNDERFLOW` if `SP >= STACK_TOP` **before** reading — i.e. popping with nothing pushed

## Exceptions

| Cause | Constant | Description |
| ------- | ---------- | ------------- |
| `0x01` | `CAUSE_UNALIGNED_ACCESS` | Non-word-aligned address, on `LW`/`SW` *or* instruction fetch |
| `0x02` | `CAUSE_DIVIDE_BY_ZERO` | `DIV`/`DIVU` when divisor is zero |
| `0x03` | `CAUSE_ARITHMETIC_OVERFLOW` | `ADD`/`ADDI`/`SUB` trap on signed overflow |
| `0x04` | `CAUSE_STACK_OVERFLOW` | `PUSH` when `SP < STACK_LIMIT` |
| `0x05` | `CAUSE_STACK_UNDERFLOW` | `POP` when `SP >= STACK_TOP` |
| `0x06` | `CAUSE_OUT_OF_BOUNDS` | Address outside `0x0000`–`0xFFFF`, on `LW`/`SW` |

Each instruction handler triggers at most one exception; there is no priority ordering between causes.

### Exception entry

| Step | Effect |
| ------ | -------- |
| 1 | `EPC` set to the faulting instruction's address |
| 2 | `CAUSE` set to the cause code |
| 3 | `PC` set to `0x8000` |
| 4 | If no handler has been installed at `0x8000` (via `load_program`), treated as unhandled: cause + `EPC` logged, CPU halts |

**`EPC` value by fault type:**

| Fault type | `EPC` value |
| ------------ | ------------- |
| Execution-time (overflow, divide-by-zero, stack fault) | `PC - 4` |
| Fetch-time (unaligned instruction fetch) | `PC` (unchanged — fetch failed before the increment) |

### Exception return

| Instruction | Operation |
| ------------- | ----------- |
| `ERET` | `PC = EPC`; clears the exception latch |

`ERET` takes no operands and resumes exactly at `EPC` — there is no instruction to modify `EPC`, so it retries the faulting instruction rather than skipping it. Until `ERET` runs, further exceptions are ignored (single exception in flight at a time).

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
| `POP rt` | `rt = mem[sp]; sp += 4` | Raises on stack underflow |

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
| `ERET` | Return from exception handler — `PC = EPC`, clears exception latch |

---

## Encoding

### I/J-type opcodes

| Mnemonic | Opcode |
| ---------- | -------- |
| `JMP` | `0x02` |
| `JAL` | `0x03` |
| `BEQ` | `0x04` |
| `BNE` | `0x05` |
| `ADDI` | `0x08` |
| `ADDIU` | `0x09` |
| `SLTI` | `0x0A` |
| `SLTIU` | `0x0B` |
| `ANDI` | `0x0C` |
| `ORI` | `0x0D` |
| `XORI` | `0x0E` |
| `LUI` | `0x0F` |
| `LW` | `0x23` |
| `SW` | `0x2B` |
| `PUSH` | `0x38` |
| `POP` | `0x39` |

### R-type functs (opcode always `0x00`)

| Mnemonic | Funct |
| ---------- | ------- |
| `SLL` | `0x00` |
| `SRL` | `0x02` |
| `SRA` | `0x03` |
| `JR` | `0x08` |
| `MFHI` | `0x10` |
| `MFLO` | `0x12` |
| `MULT` | `0x18` |
| `MULTU` | `0x19` |
| `DIV` | `0x1A` |
| `DIVU` | `0x1B` |
| `ADD` | `0x20` |
| `ADDU` | `0x21` |
| `SUB` | `0x22` |
| `SUBU` | `0x23` |
| `AND` | `0x24` |
| `OR` | `0x25` |
| `XOR` | `0x26` |
| `NOR` | `0x27` |
| `SLT` | `0x2A` |
| `SLTU` | `0x2B` |
| `ERET` | `0x3E` |
| `HALT` | `0x3F` |
