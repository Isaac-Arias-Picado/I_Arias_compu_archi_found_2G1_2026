from cpu.semantics import FP_LOAD_INFO, FP_STORE_WIDTH, LOAD_INFO, STORE_WIDTH
from isa.instructions import FP_FORMS

ALWAYS_ACTIVE = {"pc", "imem", "control"}


def modules_used(instr):
    name = instr.name
    modules = set(ALWAYS_ACTIVE)
    if instr.fmt == "A":
        modules |= {"regfile", "dmem", "writeback"}
        if name.startswith("amo"):
            modules.add("alu")
    elif name in FP_LOAD_INFO:
        modules |= {"regfile", "immgen", "alu", "dmem", "fregfile", "writeback"}
    elif name in FP_STORE_WIDTH:
        modules |= {"regfile", "immgen", "alu", "dmem", "fregfile"}
    elif name in FP_FORMS:
        form = FP_FORMS[name]
        modules |= {"fregfile", "fpu", "writeback"}
        if "x" in (form.dest, form.src1):
            modules.add("regfile")
    elif instr.fmt == "R":
        modules |= {"regfile", "alu", "writeback"}
    elif name in LOAD_INFO:
        modules |= {"regfile", "immgen", "alu", "dmem", "writeback"}
    elif name in STORE_WIDTH:
        modules |= {"regfile", "immgen", "alu", "dmem"}
    elif instr.fmt == "B":
        modules |= {"regfile", "immgen", "alu", "branch"}
    elif name == "lui":
        modules |= {"immgen", "writeback"}
    elif name == "auipc":
        modules |= {"immgen", "alu", "writeback"}
    elif name == "jal":
        modules |= {"immgen", "branch", "writeback"}
    elif name == "jalr":
        modules |= {"regfile", "immgen", "alu", "branch", "writeback"}
    elif instr.fmt == "I" and name not in ("ecall", "ebreak", "fence"):
        modules |= {"regfile", "immgen", "alu", "writeback"}
    return modules
