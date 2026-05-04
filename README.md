# risc simulator

A MIPS-inspired RISC CPU simulator with a custom assembler.

![image](./__project_image__/download.jpeg)

## Overview

Simulates a 32-register RISC CPU loosely based on the MIPS architecture. Includes a two-pass assembler that converts assembly source into machine code, which the CPU then fetches and executes.

Implements a subset of the MIPS integer instruction set, such as arithmetic, logical, shift, memory, and branch instructions, along with a basic exception handling mechanism for arithmetic overflow, divide by zero, unaligned access, and stack overflow.

I built this as a learning project to understand CPU architecture from the ground up. I started with only a basic understanding of the fetch–decode–execute cycle and very limited exposure to assembly, so diving straight into implementing an ISA and CPU model was probably not the most sensible idea in hindsight. See `ref.md` for the full instruction set reference.

## Features

- 32 general purpose registers, with R0 hardwired to zero
- HI/LO registers for multiply and divide
- Two-pass assembler with label resolution and PC-relative branch encoding
- Signed/unsigned variants for arithmetic and comparison instructions
- Hardware exceptions with configurable handler at `0x8000`
- Separate memory module with alignment checking

## Usage

~~~bash
python main.py
~~~
