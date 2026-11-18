from cpu.semantics import LOAD_INFO, STORE_WIDTH

ALWAYS_ACTIVE = {"pc", "imem", "control"}


def modules_used(instr):
    name = instr.name
    modules = set(ALWAYS_ACTIVE)
    if instr.fmt == "R":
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
