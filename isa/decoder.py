from dataclasses import dataclass

from isa import compressed, instructions as ins

MASK32 = 0xFFFFFFFF


class DecodeError(Exception):
    pass


@dataclass(frozen=True)
class Instruction:
    name: str
    fmt: str
    rd: int = 0
    rs1: int = 0
    rs2: int = 0
    imm: int = 0
    word: int = 0
    rs3: int = 0
    rm: int = 0
    size: int = 4


def sign_extend(value, bits):
    sign = 1 << (bits - 1)
    return (value & (sign - 1)) - (value & sign)


def imm_i(w):
    return sign_extend(w >> 20, 12)


def imm_s(w):
    return sign_extend(((w >> 25) << 5) | ((w >> 7) & 0x1F), 12)


def imm_b(w):
    value = (
        ((w >> 31) & 1) << 12
        | ((w >> 7) & 1) << 11
        | ((w >> 25) & 0x3F) << 5
        | ((w >> 8) & 0xF) << 1
    )
    return sign_extend(value, 13)


def imm_u(w):
    return sign_extend(w & 0xFFFFF000, 32)


def imm_j(w):
    value = (
        ((w >> 31) & 1) << 20
        | ((w >> 12) & 0xFF) << 12
        | ((w >> 20) & 1) << 11
        | ((w >> 21) & 0x3FF) << 1
    )
    return sign_extend(value, 21)


def decode(word):
    word &= MASK32
    if word & 3 != 3:
        try:
            _, form, fields, imm = compressed.unpack(word & 0xffff)
        except ValueError as error:
            raise DecodeError(str(error)) from None
        rd, rs1, rs2 = (fields.get(reg, reg) for reg in form.registers)
        return Instruction(form.operation, form.fmt, rd, rs1, rs2,
                           imm << 12 if form.fmt == "U" else imm, word & 0xffff, size=2)
    opcode = word & 0x7F
    rd = (word >> 7) & 0x1F
    f3 = (word >> 12) & 0x7
    rs1 = (word >> 15) & 0x1F
    rs2 = (word >> 20) & 0x1F
    f7 = (word >> 25) & 0x7F

    def make(name, fmt, **fields):
        return Instruction(name, fmt, word=word, **fields)

    if opcode == 0x2f and f3 == 2:
        name = ins.AMO_BY_FUNCT5.get(word >> 27)
        if name and (name != "lr.w" or rs2 == 0):
            return make(name, "A", rd=rd, rs1=rs1, rs2=rs2)
    if opcode == ins.OP_LUI:
        return make("lui", "U", rd=rd, imm=imm_u(word))
    if opcode == ins.OP_AUIPC:
        return make("auipc", "U", rd=rd, imm=imm_u(word))
    if opcode == ins.OP_JAL:
        return make("jal", "J", rd=rd, imm=imm_j(word))
    if opcode == ins.OP_JALR and f3 == 0:
        return make("jalr", "I", rd=rd, rs1=rs1, imm=imm_i(word))
    if opcode == ins.OP_BRANCH and f3 in ins.BRANCH_BY_F3:
        return make(ins.BRANCH_BY_F3[f3], "B", rs1=rs1, rs2=rs2, imm=imm_b(word))
    if opcode == ins.OP_LOAD and f3 in ins.LOAD_BY_F3:
        return make(ins.LOAD_BY_F3[f3], "I", rd=rd, rs1=rs1, imm=imm_i(word))
    if opcode == ins.OP_STORE and f3 in ins.STORE_BY_F3:
        return make(ins.STORE_BY_F3[f3], "S", rs1=rs1, rs2=rs2, imm=imm_s(word))
    if opcode == ins.OP_IMM:
        if (f3, f7) in ins.I_SHIFT_BY_KEY:
            return make(ins.I_SHIFT_BY_KEY[(f3, f7)], "I", rd=rd, rs1=rs1, imm=rs2)
        if f3 in ins.I_ALU_BY_F3:
            return make(ins.I_ALU_BY_F3[f3], "I", rd=rd, rs1=rs1, imm=imm_i(word))
    if opcode == ins.OP_REG and (f3, f7) in ins.R_BY_KEY:
        return make(ins.R_BY_KEY[(f3, f7)], "R", rd=rd, rs1=rs1, rs2=rs2)
    if opcode == ins.OP_LOAD_FP and f3 in ins.FP_LOAD_BY_F3:
        return make(ins.FP_LOAD_BY_F3[f3], "I", rd=rd, rs1=rs1, imm=imm_i(word))
    if opcode == ins.OP_STORE_FP and f3 in ins.FP_STORE_BY_F3:
        return make(ins.FP_STORE_BY_F3[f3], "S", rs1=rs1, rs2=rs2, imm=imm_s(word))
    if opcode == ins.OP_FP or opcode in ins.FP_FUSED_OPCODES:
        fused = opcode != ins.OP_FP
        key = (opcode, None if fused else f7 >> 2, f7 & 3)
        for form in ins.FP_BY_KEY.get(key, ()):
            if (form.f3 is None or form.f3 == f3) and (form.rs2 is None or form.rs2 == rs2):
                return make(form.name, "F4" if fused else "F", rd=rd, rs1=rs1, rs2=rs2,
                            rs3=word >> 27 if fused else 0, rm=f3)
    if opcode == ins.OP_FENCE:
        return make("fence", "I")
    if opcode == ins.OP_SYSTEM and f3 == 0:
        if (word >> 20) == 0:
            return make("ecall", "I")
        if (word >> 20) == 1:
            return make("ebreak", "I")
    raise DecodeError(f"instruccion invalida: 0x{word:08x}")
