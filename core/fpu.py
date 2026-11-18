import math
import struct
from fractions import Fraction

from isa.decoder import sign_extend

MASK32 = 0xFFFFFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF
NAN_S = 0x7FC00000
NAN_D = 0x7FF8000000000000
INF = math.inf
INT_MIN = -(1 << 31)
INT_MAX = (1 << 31) - 1


def bits_to_float(bits, prec):
    if prec == "s":
        return struct.unpack("<f", (bits & MASK32).to_bytes(4, "little"))[0]
    return struct.unpack("<d", (bits & MASK64).to_bytes(8, "little"))[0]


def float_to_bits(x, prec):
    if x != x:
        return NAN_S if prec == "s" else NAN_D
    if prec == "s":
        try:
            return int.from_bytes(struct.pack("<f", x), "little")
        except OverflowError:
            return 0x7F800000 if x > 0 else 0xFF800000
    return int.from_bytes(struct.pack("<d", x), "little")


def classify(bits, prec):
    exp_bits, frac_bits = (8, 23) if prec == "s" else (11, 52)
    sign = (bits >> (exp_bits + frac_bits)) & 1
    exp = (bits >> frac_bits) & ((1 << exp_bits) - 1)
    frac = bits & ((1 << frac_bits) - 1)
    if exp == (1 << exp_bits) - 1:
        if frac == 0:
            return 1 << (0 if sign else 7)
        return 1 << (9 if frac >> (frac_bits - 1) else 8)
    if exp == 0:
        if frac == 0:
            return 1 << (3 if sign else 4)
        return 1 << (2 if sign else 5)
    return 1 << (1 if sign else 6)


def round_to_int(x, rm):
    if rm == 1:
        return math.trunc(x)
    if rm == 2:
        return math.floor(x)
    if rm == 3:
        return math.ceil(x)
    if rm == 4:
        base = math.floor(abs(x))
        if abs(x) - base >= 0.5:
            base += 1
        return base if x >= 0 else -base
    return round(x)


def float_to_int(x, rm, signed):
    low, high = (INT_MIN, INT_MAX) if signed else (0, MASK32)
    if x != x or x == INF:
        return high & MASK32
    if x == -INF:
        return low & MASK32
    return min(max(round_to_int(x, rm), low), high) & MASK32


def sign_op(op, a, b, width):
    sign = 1 << (width - 1)
    if op == "fsgnj":
        s = b & sign
    elif op == "fsgnjn":
        s = ~b & sign
    else:
        s = (a ^ b) & sign
    return (a & ~sign) | s


def min_max(op, a, b, prec):
    x, y = bits_to_float(a, prec), bits_to_float(b, prec)
    if x != x and y != y:
        return NAN_S if prec == "s" else NAN_D
    if x != x:
        return b
    if y != y:
        return a
    if x == y:
        if x == 0 and (math.copysign(1.0, x) < 0) != (math.copysign(1.0, y) < 0):
            first_negative = math.copysign(1.0, x) < 0
            negative = a if first_negative else b
            positive = b if first_negative else a
            return negative if op == "fmin" else positive
        return a
    if op == "fmin":
        return a if x < y else b
    return a if x > y else b


def divide(x, y):
    if y == 0:
        if x == 0 or x != x:
            return math.nan
        return math.copysign(INF, x) * math.copysign(1.0, y)
    return x / y


def fused(x, y, z):
    if all(math.isfinite(v) for v in (x, y, z)):
        exact = Fraction(x) * Fraction(y) + Fraction(z)
        if exact != 0:
            try:
                return float(exact)
            except OverflowError:
                return INF if exact > 0 else -INF
        if x == 0 or y == 0 or z == 0:
            return x * y + z
        return 0.0
    return x * y + z


ARITHMETIC = {
    "fadd": lambda x, y: x + y,
    "fsub": lambda x, y: x - y,
    "fmul": lambda x, y: x * y,
    "fdiv": divide,
}

FUSED = {
    "fmadd": lambda x, y, z: fused(x, y, z),
    "fmsub": lambda x, y, z: fused(x, y, -z),
    "fnmsub": lambda x, y, z: fused(-x, y, z),
    "fnmadd": lambda x, y, z: fused(-x, y, -z),
}


def compute(form, a, b, c, rm):
    op, sp, dp = form.op, form.sprec, form.dprec
    if op in ARITHMETIC:
        r = ARITHMETIC[op](bits_to_float(a, sp), bits_to_float(b, sp))
        return float_to_bits(r, dp)
    if op in FUSED:
        r = FUSED[op](bits_to_float(a, sp), bits_to_float(b, sp), bits_to_float(c, sp))
        return float_to_bits(r, dp)
    if op == "fsqrt":
        x = bits_to_float(a, sp)
        return float_to_bits(math.nan if x != x or x < 0 else math.sqrt(x), dp)
    if op in ("fsgnj", "fsgnjn", "fsgnjx"):
        return sign_op(op, a, b, 32 if sp == "s" else 64)
    if op in ("fmin", "fmax"):
        return min_max(op, a, b, sp)
    if op in ("fle", "flt", "feq"):
        x, y = bits_to_float(a, sp), bits_to_float(b, sp)
        if x != x or y != y:
            return 0
        return int({"fle": x <= y, "flt": x < y, "feq": x == y}[op])
    if op == "fclass":
        return classify(a, sp)
    if op == "fcvt_w":
        return float_to_int(bits_to_float(a, sp), rm, True)
    if op == "fcvt_wu":
        return float_to_int(bits_to_float(a, sp), rm, False)
    if op == "fcvt_from_w":
        return float_to_bits(float(sign_extend(a, 32)), dp)
    if op == "fcvt_from_wu":
        return float_to_bits(float(a & MASK32), dp)
    if op in ("fcvt_s_d", "fcvt_d_s"):
        return float_to_bits(bits_to_float(a, sp), dp)
    if op in ("fmv_x_w", "fmv_w_x"):
        return a & MASK32
    raise ValueError(f"operacion de punto flotante desconocida: {op}")
