from isa.decoder import sign_extend

MASK32 = 0xFFFFFFFF
INT_MIN = -(1 << 31)


def _s(value):
    return sign_extend(value, 32)


def _div(a, b):
    if b == 0:
        return MASK32
    if _s(a) == INT_MIN and _s(b) == -1:
        return a
    q = abs(_s(a)) // abs(_s(b))
    return (-q if (_s(a) < 0) != (_s(b) < 0) else q) & MASK32


def _rem(a, b):
    if b == 0:
        return a
    if _s(a) == INT_MIN and _s(b) == -1:
        return 0
    r = abs(_s(a)) % abs(_s(b))
    return (-r if _s(a) < 0 else r) & MASK32


OPERATIONS = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "sll": lambda a, b: a << (b & 31),
    "slt": lambda a, b: int(_s(a) < _s(b)),
    "sltu": lambda a, b: int(a < b),
    "xor": lambda a, b: a ^ b,
    "srl": lambda a, b: a >> (b & 31),
    "sra": lambda a, b: _s(a) >> (b & 31),
    "or": lambda a, b: a | b,
    "and": lambda a, b: a & b,
    "mul": lambda a, b: a * b,
    "mulh": lambda a, b: (_s(a) * _s(b)) >> 32,
    "mulhsu": lambda a, b: (_s(a) * b) >> 32,
    "mulhu": lambda a, b: (a * b) >> 32,
    "div": _div,
    "divu": lambda a, b: MASK32 if b == 0 else a // b,
    "rem": _rem,
    "remu": lambda a, b: a if b == 0 else a % b,
}

BRANCH_CONDITIONS = {
    "beq": lambda a, b: a == b,
    "bne": lambda a, b: a != b,
    "blt": lambda a, b: _s(a) < _s(b),
    "bge": lambda a, b: _s(a) >= _s(b),
    "bltu": lambda a, b: a < b,
    "bgeu": lambda a, b: a >= b,
}


def alu(op, a, b):
    return OPERATIONS[op](a & MASK32, b & MASK32) & MASK32


def branch_taken(name, a, b):
    return BRANCH_CONDITIONS[name](a & MASK32, b & MASK32)
