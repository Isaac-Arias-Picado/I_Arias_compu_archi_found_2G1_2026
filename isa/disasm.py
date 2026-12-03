from isa import compressed
from core.fregisters import FP_ABI_NAMES
from core.registers import ABI_NAMES
from isa.instructions import FP_FORMS, FP_LOADS, FP_STORES, RM_DYNAMIC, RM_NAMES

NO_OPERANDS = {"ecall", "ebreak", "fence"}
RM_BY_VALUE = {v: k for k, v in RM_NAMES.items()}


def format_fp(i):
    form = FP_FORMS[i.name]
    names = {"x": ABI_NAMES, "f": FP_ABI_NAMES}
    fields = ((form.dest, i.rd), (form.src1, i.rs1), (form.src2, i.rs2), (form.src3, i.rs3))
    operands = [names[kind][index] for kind, index in fields if kind]
    if form.rm and i.rm != RM_DYNAMIC:
        operands.append(RM_BY_VALUE.get(i.rm, str(i.rm)))
    return f"{i.name} {', '.join(operands)}"


def format_instruction(i):
    name = i.name
    rd, rs1, rs2 = ABI_NAMES[i.rd], ABI_NAMES[i.rs1], ABI_NAMES[i.rs2]
    if i.size == 2:
        mnemonic, form, fields, imm = compressed.unpack(i.word)
        args = []
        for token in form.args.split():
            if token in ("imm", "target"):
                args.append(str(imm))
            elif token in ("mem", "memsp"):
                args.append(f"{imm}({ABI_NAMES[fields.get('rx', 2)]})")
            elif token == "sp":
                args.append("sp")
            else:
                names = FP_ABI_NAMES if token.startswith("f") else ABI_NAMES
                args.append(names[fields[token.removeprefix("f")]])
        return ("c." + mnemonic + " " + ", ".join(args)).rstrip()
    if i.fmt == "A":
        order = ("", ".rl", ".aq", ".aqrl")[(i.word >> 25) & 3]
        args = [rd, f"({rs1})"] if name == "lr.w" else [rd, rs2, f"({rs1})"]
        return name + order + " " + ", ".join(args)
    if name in NO_OPERANDS:
        return name
    if name in FP_LOADS:
        return f"{name} {FP_ABI_NAMES[i.rd]}, {i.imm}({rs1})"
    if name in FP_STORES:
        return f"{name} {FP_ABI_NAMES[i.rs2]}, {i.imm}({rs1})"
    if name in FP_FORMS:
        return format_fp(i)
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
