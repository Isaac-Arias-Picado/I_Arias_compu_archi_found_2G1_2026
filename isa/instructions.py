from dataclasses import dataclass

AMO_FUNCT5 = {
    "lr.w": 2, "sc.w": 3, "amoswap.w": 1, "amoadd.w": 0, "amoxor.w": 4,
    "amoand.w": 12, "amoor.w": 8, "amomin.w": 16, "amomax.w": 20,
    "amominu.w": 24, "amomaxu.w": 28,
}
AMO_BY_FUNCT5 = {value: name for name, value in AMO_FUNCT5.items()}

OP_LUI = 0b0110111
OP_AUIPC = 0b0010111
OP_JAL = 0b1101111
OP_JALR = 0b1100111
OP_BRANCH = 0b1100011
OP_LOAD = 0b0000011
OP_STORE = 0b0100011
OP_IMM = 0b0010011
OP_REG = 0b0110011
OP_FENCE = 0b0001111
OP_SYSTEM = 0b1110011

R_TYPE = {
    ("add", 0b000, 0b0000000),
    ("sub", 0b000, 0b0100000),
    ("sll", 0b001, 0b0000000),
    ("slt", 0b010, 0b0000000),
    ("sltu", 0b011, 0b0000000),
    ("xor", 0b100, 0b0000000),
    ("srl", 0b101, 0b0000000),
    ("sra", 0b101, 0b0100000),
    ("or", 0b110, 0b0000000),
    ("and", 0b111, 0b0000000),
    ("mul", 0b000, 0b0000001),
    ("mulh", 0b001, 0b0000001),
    ("mulhsu", 0b010, 0b0000001),
    ("mulhu", 0b011, 0b0000001),
    ("div", 0b100, 0b0000001),
    ("divu", 0b101, 0b0000001),
    ("rem", 0b110, 0b0000001),
    ("remu", 0b111, 0b0000001),
}

I_ALU = {
    ("addi", 0b000),
    ("slti", 0b010),
    ("sltiu", 0b011),
    ("xori", 0b100),
    ("ori", 0b110),
    ("andi", 0b111),
}

I_SHIFT = {
    ("slli", 0b001, 0b0000000),
    ("srli", 0b101, 0b0000000),
    ("srai", 0b101, 0b0100000),
}

LOADS = {
    ("lb", 0b000),
    ("lh", 0b001),
    ("lw", 0b010),
    ("lbu", 0b100),
    ("lhu", 0b101),
}

STORES = {
    ("sb", 0b000),
    ("sh", 0b001),
    ("sw", 0b010),
}

BRANCHES = {
    ("beq", 0b000),
    ("bne", 0b001),
    ("blt", 0b100),
    ("bge", 0b101),
    ("bltu", 0b110),
    ("bgeu", 0b111),
}

OP_LOAD_FP = 0b0000111
OP_STORE_FP = 0b0100111
OP_FMADD = 0b1000011
OP_FMSUB = 0b1000111
OP_FNMSUB = 0b1001011
OP_FNMADD = 0b1001111
OP_FP = 0b1010011

FP_LOADS = {"flw": 0b010, "fld": 0b011}
FP_STORES = {"fsw": 0b010, "fsd": 0b011}
FP_FUSED = {"fmadd": OP_FMADD, "fmsub": OP_FMSUB, "fnmsub": OP_FNMSUB, "fnmadd": OP_FNMADD}

RM_NAMES = {"rne": 0, "rtz": 1, "rdn": 2, "rup": 3, "rmm": 4, "dyn": 7}
RM_DYNAMIC = 7


@dataclass(frozen=True)
class FpForm:
    name: str
    op: str
    opcode: int
    fmt: int
    funct5: int | None
    f3: int | None
    rs2: int | None
    dest: str
    src1: str
    src2: str | None
    src3: str | None
    rm: bool
    sprec: str
    dprec: str


def _build_fp_forms():
    forms = []

    def add(name, op, fmt, funct5, f3, rs2, dest, src1, src2, rm, sprec, dprec,
            src3=None, opcode=OP_FP):
        forms.append(FpForm(name, op, opcode, fmt, funct5, f3, rs2, dest, src1,
                            src2, src3, rm, sprec, dprec))

    for fmt, p in ((0, "s"), (1, "d")):
        for op, funct5 in (("fadd", 0b00000), ("fsub", 0b00001),
                           ("fmul", 0b00010), ("fdiv", 0b00011)):
            add(f"{op}.{p}", op, fmt, funct5, None, None, "f", "f", "f", True, p, p)
        add(f"fsqrt.{p}", "fsqrt", fmt, 0b01011, None, 0, "f", "f", None, True, p, p)
        for op, f3 in (("fsgnj", 0), ("fsgnjn", 1), ("fsgnjx", 2)):
            add(f"{op}.{p}", op, fmt, 0b00100, f3, None, "f", "f", "f", False, p, p)
        for op, f3 in (("fmin", 0), ("fmax", 1)):
            add(f"{op}.{p}", op, fmt, 0b00101, f3, None, "f", "f", "f", False, p, p)
        for op, f3 in (("fle", 0), ("flt", 1), ("feq", 2)):
            add(f"{op}.{p}", op, fmt, 0b10100, f3, None, "x", "f", "f", False, p, p)
        add(f"fclass.{p}", "fclass", fmt, 0b11100, 1, 0, "x", "f", None, False, p, p)
        add(f"fcvt.w.{p}", "fcvt_w", fmt, 0b11000, None, 0, "x", "f", None, True, p, p)
        add(f"fcvt.wu.{p}", "fcvt_wu", fmt, 0b11000, None, 1, "x", "f", None, True, p, p)
        add(f"fcvt.{p}.w", "fcvt_from_w", fmt, 0b11010, None, 0, "f", "x", None,
            p == "s", p, p)
        add(f"fcvt.{p}.wu", "fcvt_from_wu", fmt, 0b11010, None, 1, "f", "x", None,
            p == "s", p, p)
        for op, opcode in FP_FUSED.items():
            add(f"{op}.{p}", op, fmt, None, None, None, "f", "f", "f", True, p, p,
                src3="f", opcode=opcode)
    add("fcvt.s.d", "fcvt_s_d", 0, 0b01000, None, 1, "f", "f", None, True, "d", "s")
    add("fcvt.d.s", "fcvt_d_s", 1, 0b01000, None, 0, "f", "f", None, False, "s", "d")
    add("fmv.x.w", "fmv_x_w", 0, 0b11100, 0, 0, "x", "f", None, False, "s", "s")
    add("fmv.w.x", "fmv_w_x", 0, 0b11110, 0, 0, "f", "x", None, False, "s", "s")
    return forms


_FP_FORM_LIST = _build_fp_forms()
FP_FORMS = {f.name: f for f in _FP_FORM_LIST}
FP_BY_KEY = {}
for _f in _FP_FORM_LIST:
    FP_BY_KEY.setdefault((_f.opcode, _f.funct5, _f.fmt), []).append(_f)
FP_LOAD_BY_F3 = {f3: n for n, f3 in FP_LOADS.items()}
FP_STORE_BY_F3 = {f3: n for n, f3 in FP_STORES.items()}
FP_FUSED_OPCODES = set(FP_FUSED.values())

R_BY_KEY = {(f3, f7): n for n, f3, f7 in R_TYPE}
I_ALU_BY_F3 = {f3: n for n, f3 in I_ALU}
I_SHIFT_BY_KEY = {(f3, f7): n for n, f3, f7 in I_SHIFT}
LOAD_BY_F3 = {f3: n for n, f3 in LOADS}
STORE_BY_F3 = {f3: n for n, f3 in STORES}
BRANCH_BY_F3 = {f3: n for n, f3 in BRANCHES}
