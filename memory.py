from exceptions import CPUException

class Memory:
    SIZE = 65536

    CAUSE_UNALIGNED_ACCESS = 0x01

    def __init__(self):
        self._data = [0] * (self.SIZE // 4)

    def _check(self, addr: int) -> int:
        addr &= 0xFFFF

        if addr % 4 != 0:
            raise CPUException(self.CAUSE_UNALIGNED_ACCESS)

        return addr >> 2
    
    def read(self, addr: int) -> int:
        return self._data[self._check(addr)]

    def write(self, addr: int, value: int) -> None:
        self._data[self._check(addr)] = value & 0xFFFFFFFF

    def dump(self, start: int, length: int = 16) -> None:
        print(f"MEMORY [{start:#010x} - {start + length * 4 - 4:#010x}]")

        for i in range(length):
            addr = start + i * 4

            try:
                val = self.read(addr)
                print(f"    {addr:#010x}: {val:#010x}")
            except ValueError:
                print(f"    {addr:#010x}: <unaligned>")

if __name__ == "__main__":
    mem = Memory()

    mem.write(0x0010, 0x1234)
    mem.write(0x0014, 0x5678)

    assert mem.read(0x0010) == 0x1234
    assert mem.read(0x0014) == 0x5678

    try:
        mem.read(0x0011)
        assert False, "Should have raised"
    except ValueError:
        pass

    mem.dump(0x0010, length=4)

    print("\nAll checks passed.")
