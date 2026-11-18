from core.fpu import MASK32, MASK64, NAN_S

FP_ABI_NAMES = (
    [f"ft{i}" for i in range(8)]
    + ["fs0", "fs1"]
    + [f"fa{i}" for i in range(8)]
    + [f"fs{i}" for i in range(2, 12)]
    + [f"ft{i}" for i in range(8, 12)]
)

FREG_INDEX = {name: i for i, name in enumerate(FP_ABI_NAMES)}
FREG_INDEX.update({f"f{i}": i for i in range(32)})


class FloatRegisterFile:
    def __init__(self):
        self._regs = [0] * 32

    def read_double(self, index):
        return self._regs[index]

    def write_double(self, index, bits):
        self._regs[index] = bits & MASK64

    def read_single(self, index):
        value = self._regs[index]
        return value & MASK32 if value >> 32 == MASK32 else NAN_S

    def write_single(self, index, bits):
        self._regs[index] = (MASK32 << 32) | (bits & MASK32)

    def reset(self):
        self._regs = [0] * 32

    def dump(self):
        return list(self._regs)
