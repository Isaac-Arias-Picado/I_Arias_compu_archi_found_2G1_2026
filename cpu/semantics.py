from core import fpu
from isa.instructions import FP_FORMS


def _fp_source(kind, index, prec, regs, fregs):
    if kind is None:
        return 0
    if kind == "x":
        return regs.read(index)
    return fregs.read_single(index) if prec == "s" else fregs.read_double(index)


def fp_operands(instr, regs, fregs):
    form = FP_FORMS[instr.name]
    return (
        _fp_source(form.src1, instr.rs1, form.sprec, regs, fregs),
        _fp_source(form.src2, instr.rs2, form.sprec, regs, fregs),
        _fp_source(form.src3, instr.rs3, form.sprec, regs, fregs),
    )


def fp_write(instr, regs, fregs, value):
    form = FP_FORMS[instr.name]
    if form.dest == "x":
        regs.write(instr.rd, value)
    elif form.dprec == "s":
        fregs.write_single(instr.rd, value)
    else:
        fregs.write_double(instr.rd, value)


def execute_fp(instr, regs, fregs):
    a, b, c = fp_operands(instr, regs, fregs)
    fp_write(instr, regs, fregs, fpu.compute(FP_FORMS[instr.name], a, b, c, instr.rm))


def fp_load(instr, fregs, value):
    if FP_LOAD_INFO[instr.name] == 4:
        fregs.write_single(instr.rd, value)
    else:
        fregs.write_double(instr.rd, value)


def fp_store_value(instr, fregs):
    if FP_STORE_WIDTH[instr.name] == 4:
        return fregs.read_single(instr.rs2)
    return fregs.read_double(instr.rs2)


ALU_IMM = {
    "addi": "add",
    "slti": "slt",
    "sltiu": "sltu",
    "xori": "xor",
    "ori": "or",
    "andi": "and",
    "slli": "sll",
    "srli": "srl",
    "srai": "sra",
}

LOAD_INFO = {
    "lb": (1, True),
    "lh": (2, True),
    "lw": (4, False),
    "lbu": (1, False),
    "lhu": (2, False),
}

STORE_WIDTH = {"sb": 1, "sh": 2, "sw": 4}

FP_LOAD_INFO = {"flw": 4, "fld": 8}
FP_STORE_WIDTH = {"fsw": 4, "fsd": 8}

SYSCALL_EXIT = (93, 10)
REG_A0 = 10
REG_A7 = 17
REG_RA = 1
REG_SP = 2
