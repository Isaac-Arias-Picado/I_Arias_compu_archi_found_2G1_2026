from dataclasses import dataclass, replace

from core import fpu
from core.alu import alu, branch_taken
from cpu.base import ExecutionError
from cpu.semantics import (
    ALU_IMM, FP_LOAD_INFO, FP_STORE_WIDTH, LOAD_INFO, REG_A0, REG_A7, STORE_WIDTH,
    SYSCALL_EXIT, fp_dest, fp_operands, fp_store_value,
)
from isa.decoder import decode, sign_extend
from isa.instructions import FP_FORMS

MASK32 = 0xFFFFFFFF


@dataclass(frozen=True)
class Operands:
    """Lo que ID lee de los registros y entrega a EX."""
    a: int = 0
    b: int = 0
    fp: tuple = None
    fp_store: int = None
    system: tuple = None


@dataclass(frozen=True)
class Result:
    """Lo que viaja de EX a MEM y de MEM a WB."""
    value: int = 0
    dest: str = None
    address: int = None
    data: int = None
    next_pc: int = 0
    halt: bool = False
    exit_code: int = None


def instruction_size(word):
    return 4 if word & 3 == 3 else 2


def fetch(memory, pc):
    """IF: lee la palabra de instruccion en el PC."""
    low = memory.read(pc, 2)
    if instruction_size(low) == 2:
        return low
    return low | memory.read(pc + 2, 2) << 16


def decode_operands(word, regs, fregs):
    """ID: decodifica la palabra y lee los registros fuente."""
    instr = decode(word)
    name = instr.name
    ops = Operands(a=regs.read(instr.rs1), b=regs.read(instr.rs2))
    if name in FP_STORE_WIDTH:
        ops = replace(ops, fp_store=fp_store_value(instr, fregs))
    elif instr.fmt in ("F", "F4"):
        ops = replace(ops, fp=fp_operands(instr, regs, fregs))
    elif name in ("ecall", "ebreak"):
        ops = replace(ops, system=(regs.read(REG_A7), regs.read(REG_A0)))
    return instr, ops


def execute(i, ops, pc):
    """EX: ALU, FPU, direccion efectiva y siguiente PC. No toca registros ni memoria."""
    name, a, b = i.name, ops.a, ops.b
    r = Result(next_pc=pc + i.size)
    if i.fmt == 'A':
        r = replace(r, address=a, data=b, dest='x')
    elif i.fmt == "R":
        r = replace(r, value=alu(name, a, b), dest="x")
    elif name in ALU_IMM:
        r = replace(r, value=alu(ALU_IMM[name], a, i.imm), dest="x")
    elif name in LOAD_INFO:
        r = replace(r, address=(a + i.imm) & MASK32, dest="x")
    elif name in STORE_WIDTH:
        r = replace(r, address=(a + i.imm) & MASK32, data=b)
    elif name in FP_LOAD_INFO:
        dest = "fs" if FP_LOAD_INFO[name] == 4 else "fd"
        r = replace(r, address=(a + i.imm) & MASK32, dest=dest)
    elif name in FP_STORE_WIDTH:
        r = replace(r, address=(a + i.imm) & MASK32, data=ops.fp_store)
    elif i.fmt in ("F", "F4"):
        x, y, z = ops.fp
        r = replace(r, value=fpu.compute(FP_FORMS[name], x, y, z, i.rm), dest=fp_dest(i))
    elif i.fmt == "B":
        if branch_taken(name, a, b):
            r = replace(r, next_pc=pc + i.imm)
    elif name == "lui":
        r = replace(r, value=i.imm, dest="x")
    elif name == "auipc":
        r = replace(r, value=pc + i.imm, dest="x")
    elif name == "jal":
        r = replace(r, value=pc + i.size, dest="x", next_pc=pc + i.imm)
    elif name == "jalr":
        r = replace(r, value=pc + i.size, dest="x", next_pc=(a + i.imm) & ~1)
    elif name == "ecall":
        service, a0 = ops.system
        if service not in SYSCALL_EXIT:
            raise ExecutionError(f"ecall no soportada: {service}")
        r = replace(r, halt=True, exit_code=a0)
    elif name == "ebreak":
        r = replace(r, halt=True, exit_code=ops.system[1])
    return replace(r, next_pc=r.next_pc & MASK32)


def access_memory(i, r, memory):
    """MEM: lee (deja el dato en value) o escribe en la memoria de datos."""
    name = i.name
    if i.fmt == 'A':
        return replace(r, value=memory.atomic_word(name, r.address, r.data))
    if name in LOAD_INFO:
        width, signed = LOAD_INFO[name]
        data = memory.read(r.address, width)
        return replace(r, value=sign_extend(data, 8 * width) if signed else data)
    if name in FP_LOAD_INFO:
        return replace(r, value=memory.read(r.address, FP_LOAD_INFO[name]))
    if name in STORE_WIDTH:
        memory.write(r.address, STORE_WIDTH[name], r.data)
    elif name in FP_STORE_WIDTH:
        memory.write(r.address, FP_STORE_WIDTH[name], r.data)
    return r


def write_back(i, r, regs, fregs):
    """WB: escribe el valor en el registro destino."""
    if r.dest == "x":
        regs.write(i.rd, r.value)
    elif r.dest == "fs":
        fregs.write_single(i.rd, r.value)
    elif r.dest == "fd":
        fregs.write_double(i.rd, r.value)