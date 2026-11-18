MASK32 = 0xFFFFFFFF

ABI_NAMES = [
    "zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2",
    "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5",
    "a6", "a7", "s2", "s3", "s4", "s5", "s6", "s7",
    "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6",
]

REG_INDEX = {name: i for i, name in enumerate(ABI_NAMES)}
REG_INDEX.update({f"x{i}": i for i in range(32)})
REG_INDEX["fp"] = 8


class RegisterFile:
    def __init__(self):
        self._regs = [0] * 32

    def read(self, index):
        return self._regs[index]

    def write(self, index, value):
        if index != 0:
            self._regs[index] = value & MASK32

    def reset(self):
        self._regs = [0] * 32

    def dump(self):
        return list(self._regs)
