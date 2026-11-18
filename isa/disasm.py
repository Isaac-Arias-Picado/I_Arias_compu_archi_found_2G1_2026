from core.registers import ABI_NAMES

NO_OPERANDS = {"ecall", "ebreak", "fence"}


def format_instruction(i):
    name = i.name
    rd, rs1, rs2 = ABI_NAMES[i.rd], ABI_NAMES[i.rs1], ABI_NAMES[i.rs2]
    if name in NO_OPERANDS:
        return name
    if i.fmt == "R":
        return f"{name} {rd}, {rs1}, {rs2}"
    if i.fmt == "S":
        return f"{name} {rs2}, {i.imm}({rs1})"
    if i.fmt == "B":
        return f"{name} {rs1}, {rs2}, {i.imm:+d}"
    if i.fmt == "U":
        return f"{name} {rd}, {(i.imm >> 12) & 0xFFFFF:#x}"
    if i.fmt == "J":
        return f"{name} {rd}, {i.imm:+d}"
    if name in ("lb", "lh", "lw", "lbu", "lhu", "jalr"):
        return f"{name} {rd}, {i.imm}({rs1})"
    return f"{name} {rd}, {rs1}, {i.imm}"
