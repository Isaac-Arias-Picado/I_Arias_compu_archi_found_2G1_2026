import re
import struct
from dataclasses import dataclass

from core.fregisters import FREG_INDEX
from core.registers import REG_INDEX
from isa import compressed, instructions as ins
from isa.decoder import sign_extend

MASK32 = 0xFFFFFFFF
DATA_ALIGN = 16
NOP = 0x00000013

R_OPS = {n: (f3, f7) for n, f3, f7 in ins.R_TYPE}
I_ALU_OPS = {n: f3 for n, f3 in ins.I_ALU}
I_SHIFT_OPS = {n: (f3, f7) for n, f3, f7 in ins.I_SHIFT}
LOAD_OPS = {n: f3 for n, f3 in ins.LOADS}
STORE_OPS = {n: f3 for n, f3 in ins.STORES}
BRANCH_OPS = {n: f3 for n, f3 in ins.BRANCHES}

WORD_DIRECTIVES = {
    ".word": 4, ".4byte": 4, ".long": 4,
    ".half": 2, ".short": 2, ".2byte": 2, ".hword": 2,
    ".byte": 1,
    ".quad": 8, ".8byte": 8, ".dword": 8,
}
NATURAL_ALIGNMENT = {
    ".half": 2, ".short": 2, ".2byte": 2, ".hword": 2,
    ".word": 4, ".4byte": 4, ".long": 4, ".float": 4,
    ".quad": 8, ".8byte": 8, ".dword": 8, ".double": 8,
}
IGNORED_DIRECTIVES = {
    ".globl", ".global", ".local", ".weak", ".type", ".size", ".file",
    ".ident", ".option", ".attribute", ".addrsig", ".addrsig_sym",
    ".pushsection", ".popsection", ".previous",
}
DATA_SECTIONS = {".data", ".rodata", ".bss", ".sdata", ".sbss"}
ESCAPES = {"n": 10, "t": 9, "r": 13, "b": 8, "f": 12, "a": 7, "v": 11, "\\": 92, '"': 34, "'": 39}

LABEL_RE = re.compile(r'^("[^"]+"|[A-Za-z_.$][\w.$]*)\s*:\s*(.*)$')
NUMBER_RE = re.compile(r"[+-]?(0[xX][0-9a-fA-F]+|0[bB][01]+|\d+)")
DECIMAL_RE = re.compile(r"[+-]?\d+")
MEM_RE = re.compile(r"(.*)\(\s*([\w$]+)\s*\)")


class AssemblerError(Exception):
    pass


@dataclass
class Statement:
    line: int
    labels: list
    name: str
    args: list
    text: str


@dataclass
class Program:
    text: bytes
    data: bytes
    data_base: int
    symbols: dict
    listing: list
    entry: int

    def image(self):
        return self.text + bytes(self.data_base - len(self.text)) + self.data

    def load_into(self, memory):
        memory.load_bytes(0, self.image())


def enc_r(f7, rs2, rs1, f3, rd, op):
    return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def enc_i(imm, rs1, f3, rd, op):
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def enc_s(imm, rs2, rs1, f3, op):
    return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | ((imm & 0x1F) << 7) | op


def enc_b(imm, rs2, rs1, f3, op):
    return (
        (((imm >> 12) & 1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (f3 << 12)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 1) << 7)
        | op
    )


def enc_u(imm, rd, op):
    return ((imm & 0xFFFFF) << 12) | (rd << 7) | op


def enc_j(imm, rd, op):
    return (
        (((imm >> 20) & 1) << 31)
        | (((imm >> 1) & 0x3FF) << 21)
        | (((imm >> 11) & 1) << 20)
        | (((imm >> 12) & 0xFF) << 12)
        | (rd << 7)
        | op
    )


def strip_comment(line):
    out = []
    in_str = False
    i = 0
    while i < len(line):
        c = line[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < len(line):
                i += 1
                out.append(line[i])
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif c == "#":
            break
        else:
            out.append(c)
        i += 1
    return "".join(out).strip()


def split_args(text):
    args = []
    cur = []
    depth = 0
    in_str = False
    i = 0
    while i < len(text):
        c = text[i]
        if in_str:
            cur.append(c)
            if c == "\\" and i + 1 < len(text):
                i += 1
                cur.append(text[i])
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            cur.append(c)
        elif c == "(":
            depth += 1
            cur.append(c)
        elif c == ")":
            depth -= 1
            cur.append(c)
        elif c == "," and depth == 0:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    last = "".join(cur).strip()
    if last or args:
        args.append(last)
    return args


def parse_string(arg):
    arg = arg.strip()
    if len(arg) < 2 or arg[0] != '"' or arg[-1] != '"':
        raise AssemblerError(f"cadena invalida: {arg}")
    body = arg[1:-1]
    out = bytearray()
    i = 0
    while i < len(body):
        c = body[i]
        if c != "\\":
            out += c.encode("utf-8")
            i += 1
            continue
        i += 1
        if i >= len(body):
            raise AssemblerError(f"cadena invalida: {arg}")
        e = body[i]
        if e in "01234567":
            j = i
            while j < len(body) and j < i + 3 and body[j] in "01234567":
                j += 1
            out.append(int(body[i:j], 8) & 0xFF)
            i = j
        elif e in ESCAPES:
            out.append(ESCAPES[e])
            i += 1
        else:
            raise AssemblerError(f"escape desconocido: \\{e}")
    return bytes(out)


def parse_statements(text):
    statements = []
    carried = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        labels = carried
        carried = []
        while True:
            m = LABEL_RE.match(line)
            if not m:
                break
            labels.append(m.group(1).strip('"'))
            line = m.group(2).strip()
        if not line:
            carried = labels
            continue
        parts = line.split(None, 1)
        args = split_args(parts[1]) if len(parts) > 1 else []
        statements.append(Statement(number, labels, parts[0].lower(), args, line))
    if carried:
        statements.append(Statement(0, carried, None, [], ""))
    return statements


class _Assembler:
    def __init__(self, text):
        self.statements = parse_statements(text)
        self.symbols = {}
        self.pcrel = {}
        self.final = False

    def run(self):
        buf, labels, _ = self._pass(False)
        data_base = -(-len(buf["text"]) // DATA_ALIGN) * DATA_ALIGN
        self._set_symbols(labels, data_base)
        buf, labels, listing = self._pass(True)
        if -(-len(buf["text"]) // DATA_ALIGN) * DATA_ALIGN != data_base:
            raise AssemblerError("tamano del codigo inconsistente entre pasadas")
        return Program(
            text=bytes(buf["text"]),
            data=bytes(buf["data"]),
            data_base=data_base,
            symbols=dict(self.symbols),
            listing=listing,
            entry=self.symbols.get("main", 0),
        )

    def _set_symbols(self, labels, data_base):
        for name, (section, offset) in labels.items():
            self.symbols[name] = offset if section == "text" else data_base + offset

    def _pass(self, final):
        self.final = final
        buf = {"text": bytearray(), "data": bytearray()}
        self._labels = {}
        listing = []
        cur = "text"
        for st in self.statements:
            try:
                alignment = self._natural_alignment(st)
                buf[cur] += bytes(-len(buf[cur]) % alignment)
                for label in st.labels:
                    if label in self._labels:
                        raise AssemblerError(f"etiqueta repetida: {label}")
                    self._labels[label] = (cur, len(buf[cur]))
                if st.name is None:
                    continue
                if st.name.startswith("."):
                    cur = self._directive(st, cur, buf)
                else:
                    if cur != "text":
                        raise AssemblerError("instruccion fuera de la seccion de codigo")
                    pc = len(buf["text"])
                    for word in self._instruction(st, pc):
                        width = 2 if st.name.startswith("c.") else 4
                        listing.append((len(buf["text"]), word, st.text))
                        buf["text"] += word.to_bytes(width, "little")
            except AssemblerError as e:
                raise AssemblerError(f"linea {st.line}: {e}") from None
        return buf, self._labels, listing

    @staticmethod
    def _natural_alignment(st):
        if st.name is None:
            return 1
        if st.name.startswith("."):
            return NATURAL_ALIGNMENT.get(st.name, 1)
        return 2

    def _directive(self, st, cur, buf):
        n, a = st.name, st.args
        if n == ".text":
            return "text"
        if n in DATA_SECTIONS:
            return "data"
        if n == ".section":
            return "text" if a and a[0].strip('"').startswith(".text") else "data"
        if n in IGNORED_DIRECTIVES or n.startswith(".cfi_") or n.startswith(".loc"):
            return cur
        out = buf[cur]
        if n in (".set", ".equ"):
            if len(a) == 2:
                try:
                    self.symbols[a[0].strip('"')] = self._eval_expr(a[1].strip(), 0)
                except AssemblerError:
                    pass
        elif n in WORD_DIRECTIVES:
            width = WORD_DIRECTIVES[n]
            for arg in a:
                out += (self._eval(arg, 0) & ((1 << (8 * width)) - 1)).to_bytes(width, "little")
        elif n in (".string", ".asciz", ".ascii"):
            for arg in a:
                out += parse_string(arg)
                if n != ".ascii":
                    out.append(0)
        elif n in (".zero", ".space", ".skip"):
            out += bytes(self._eval_literal(a[0]))
        elif n == ".float":
            for arg in a:
                out += struct.pack("<f", float(arg))
        elif n == ".double":
            for arg in a:
                out += struct.pack("<d", float(arg))
        elif n in (".align", ".p2align", ".balign"):
            size = self._eval_literal(a[0])
            self._pad(out, size if n == ".balign" else 1 << size, cur == "text")
        elif n in (".comm", ".lcomm"):
            align = self._eval_literal(a[2]) if len(a) > 2 else 4
            self._pad(out, align, False)
            self._labels[a[0].strip('"')] = ("data", len(buf["data"]))
            buf["data"] += bytes(self._eval_literal(a[1]))
        else:
            raise AssemblerError(f"directiva no soportada: {n}")
        return cur

    @staticmethod
    def _pad(out, alignment, is_text):
        pad = -len(out) % alignment
        if is_text and pad % 2 == 0:
            if pad % 4:
                out += b'\x01\x00'
            for _ in range(pad // 4):
                out += NOP.to_bytes(4, "little")
        else:
            out += bytes(pad)

    def _eval_literal(self, text):
        value = self._literal(text)
        if value is None:
            raise AssemblerError(f"se esperaba un numero: {text}")
        return value

    @staticmethod
    def _literal(text):
        text = text.strip()
        if DECIMAL_RE.fullmatch(text):
            return int(text, 10)
        if NUMBER_RE.fullmatch(text):
            return int(text, 0)
        return None

    def _eval(self, text, pc):
        try:
            return self._eval_expr(text.strip(), pc)
        except AssemblerError:
            if self.final:
                raise
            return 0

    def _eval_expr(self, t, pc):
        m = re.fullmatch(r"%(hi|lo|pcrel_hi|pcrel_lo)\((.*)\)", t)
        if m:
            kind, inner = m.groups()
            v = self._eval_expr(inner.strip(), pc)
            if kind == "hi":
                return (((v & MASK32) + 0x800) >> 12) & 0xFFFFF
            if kind == "lo":
                return sign_extend(v & 0xFFF, 12)
            if kind == "pcrel_hi":
                off = v - pc
                self.pcrel[pc] = off
                return ((off + 0x800) >> 12) & 0xFFFFF
            if v not in self.pcrel:
                raise AssemblerError(f"%pcrel_lo sin %pcrel_hi asociado: {inner}")
            return sign_extend(self.pcrel[v] & 0xFFF, 12)
        value = self._literal(t)
        if value is not None:
            return value
        m = re.fullmatch(r"(.+?)\s*([+-])\s*(\d+|0[xX][0-9a-fA-F]+)", t)
        if m:
            offset = int(m.group(3), 0)
            return self._eval_expr(m.group(1), pc) + (offset if m.group(2) == "+" else -offset)
        name = re.sub(r"@plt$", "", t).strip('"')
        if name not in self.symbols:
            raise AssemblerError(f"simbolo no definido: {t}")
        return self.symbols[name]

    def _reg(self, token):
        name = token.strip().lower()
        if name not in REG_INDEX:
            raise AssemblerError(f"registro invalido: {token}")
        return REG_INDEX[name]

    def _freg(self, token):
        name = token.strip().lower()
        if name not in FREG_INDEX:
            raise AssemblerError(f"registro de punto flotante invalido: {token}")
        return FREG_INDEX[name]

    @staticmethod
    def _fp_word(form, rd, rs1, rs2, rs3, f3):
        if form.opcode == ins.OP_FP:
            return enc_r((form.funct5 << 2) | form.fmt, rs2, rs1, f3, rd, ins.OP_FP)
        return (rs3 << 27) | (form.fmt << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | form.opcode

    def _fp_instruction(self, form, a):
        kinds = [k for k in (form.dest, form.src1, form.src2, form.src3) if k]
        rm = None
        if len(a) == len(kinds) + 1 and a[-1].strip().lower() in ins.RM_NAMES:
            rm = ins.RM_NAMES[a[-1].strip().lower()]
            a = a[:-1]
        if len(a) != len(kinds):
            raise AssemblerError(f"{form.name} espera {len(kinds)} operandos")
        if rm is not None and (form.f3 is not None or not form.rm):
            raise AssemblerError(f"{form.name} no admite modo de redondeo")
        regs = iter((self._reg if k == "x" else self._freg)(t) for k, t in zip(kinds, a))
        rd, rs1 = next(regs), next(regs)
        rs2 = next(regs) if form.src2 else (form.rs2 or 0)
        rs3 = next(regs) if form.src3 else 0
        if form.f3 is not None:
            f3 = form.f3
        elif form.rm:
            f3 = ins.RM_DYNAMIC if rm is None else rm
        else:
            f3 = 0
        return self._fp_word(form, rd, rs1, rs2, rs3, f3)

    def _try_mem(self, token, pc):
        m = MEM_RE.fullmatch(token.strip())
        if not m or m.group(2).lower() not in REG_INDEX:
            return None
        offset = m.group(1).strip()
        return (self._eval(offset, pc) if offset else 0), REG_INDEX[m.group(2).lower()]

    def _mem(self, token, pc):
        result = self._try_mem(token, pc)
        if result is None:
            raise AssemblerError(f"operando de memoria invalido: {token}")
        return result

    def _check(self, value, low, high, what):
        if self.final and not low <= value <= high:
            raise AssemblerError(f"{what} fuera de rango: {value}")

    def _enc(self, name, rd=0, rs1=0, rs2=0, imm=0):
        if name in R_OPS:
            f3, f7 = R_OPS[name]
            return enc_r(f7, rs2, rs1, f3, rd, ins.OP_REG)
        if name in I_ALU_OPS:
            self._check(imm, -2048, 2047, "inmediato")
            return enc_i(imm, rs1, I_ALU_OPS[name], rd, ins.OP_IMM)
        if name in I_SHIFT_OPS:
            f3, f7 = I_SHIFT_OPS[name]
            self._check(imm, 0, 31, "cantidad de desplazamiento")
            return enc_i((f7 << 5) | (imm & 31), rs1, f3, rd, ins.OP_IMM)
        if name in LOAD_OPS:
            self._check(imm, -2048, 2047, "desplazamiento")
            return enc_i(imm, rs1, LOAD_OPS[name], rd, ins.OP_LOAD)
        if name in STORE_OPS:
            self._check(imm, -2048, 2047, "desplazamiento")
            return enc_s(imm, rs2, rs1, STORE_OPS[name], ins.OP_STORE)
        if name in BRANCH_OPS:
            self._check(imm, -4096, 4094, "salto condicional")
            if self.final and imm % 2:
                raise AssemblerError("destino de salto desalineado")
            return enc_b(imm, rs2, rs1, BRANCH_OPS[name], ins.OP_BRANCH)
        if name in ("lui", "auipc"):
            self._check(imm, -0x80000, 0xFFFFF, "inmediato superior")
            return enc_u(imm, rd, ins.OP_LUI if name == "lui" else ins.OP_AUIPC)
        if name == "jal":
            self._check(imm, -(1 << 20), (1 << 20) - 2, "salto")
            if self.final and imm % 2:
                raise AssemblerError("destino de salto desalineado")
            return enc_j(imm, rd, ins.OP_JAL)
        if name == "jalr":
            self._check(imm, -2048, 2047, "desplazamiento")
            return enc_i(imm, rs1, 0, rd, ins.OP_JALR)
        raise AssemblerError(f"instruccion no soportada: {name}")

    def _instruction(self, st, pc):
        mn, a = st.name, st.args
        reg, enc = self._reg, self._enc

        def need(count):
            if len(a) != count:
                raise AssemblerError(f"{mn} espera {count} operandos")

        def ev(text):
            return self._eval(text, pc)

        if mn.startswith("c."):
            try:
                return [compressed.encode(mn[2:], a, self, pc)]
            except ValueError as error:
                raise AssemblerError(str(error)) from None
        base, _, suffix = mn.partition(".w")
        atomic = base + ".w"
        if ".w" in mn and atomic in ins.AMO_FUNCT5:
            orders = {"": 0, ".rl": 1, ".aq": 2, ".aqrl": 3}
            if suffix not in orders:
                raise AssemblerError("sufijo de orden de memoria invalido")
            need(2 if atomic == "lr.w" else 3)
            offset, rs1 = self._mem(a[-1], pc)
            if offset:
                raise AssemblerError("la direccion atomica requiere desplazamiento cero")
            rs2 = 0 if atomic == "lr.w" else reg(a[1])
            return [enc_r(ins.AMO_FUNCT5[atomic] << 2 | orders[suffix],
                          rs2, rs1, 2, reg(a[0]), 0x2f)]
        if mn in R_OPS:
            need(3)
            return [enc(mn, rd=reg(a[0]), rs1=reg(a[1]), rs2=reg(a[2]))]
        if mn in I_ALU_OPS or mn in I_SHIFT_OPS:
            need(3)
            return [enc(mn, rd=reg(a[0]), rs1=reg(a[1]), imm=ev(a[2]))]
        if mn in LOAD_OPS:
            need(2)
            offset, rs1 = self._mem(a[1], pc)
            return [enc(mn, rd=reg(a[0]), rs1=rs1, imm=offset)]
        if mn in STORE_OPS:
            need(2)
            offset, rs1 = self._mem(a[1], pc)
            return [enc(mn, rs2=reg(a[0]), rs1=rs1, imm=offset)]
        if mn in BRANCH_OPS:
            need(3)
            return [enc(mn, rs1=reg(a[0]), rs2=reg(a[1]), imm=ev(a[2]) - pc)]
        if mn in ("lui", "auipc"):
            need(2)
            return [enc(mn, rd=reg(a[0]), imm=ev(a[1]))]
        if mn == "jal":
            if len(a) == 1:
                return [enc("jal", rd=1, imm=ev(a[0]) - pc)]
            need(2)
            return [enc("jal", rd=reg(a[0]), imm=ev(a[1]) - pc)]
        if mn == "jalr":
            if len(a) == 1:
                return [enc("jalr", rd=1, rs1=reg(a[0]))]
            if len(a) == 2:
                mem = self._try_mem(a[1], pc)
                if mem:
                    return [enc("jalr", rd=reg(a[0]), rs1=mem[1], imm=mem[0])]
                return [enc("jalr", rd=reg(a[0]), rs1=reg(a[1]))]
            need(3)
            return [enc("jalr", rd=reg(a[0]), rs1=reg(a[1]), imm=ev(a[2]))]
        if mn in ins.FP_LOADS or mn in ins.FP_STORES:
            need(2)
            offset, rs1 = self._mem(a[1], pc)
            self._check(offset, -2048, 2047, "desplazamiento")
            fp = self._freg(a[0])
            if mn in ins.FP_LOADS:
                return [enc_i(offset, rs1, ins.FP_LOADS[mn], fp, ins.OP_LOAD_FP)]
            return [enc_s(offset, fp, rs1, ins.FP_STORES[mn], ins.OP_STORE_FP)]
        if mn in ins.FP_FORMS:
            return [self._fp_instruction(ins.FP_FORMS[mn], a)]
        if mn == "ecall":
            return [0x00000073]
        if mn == "ebreak":
            return [0x00100073]
        if mn == "fence":
            return [0x0FF0000F]
        return self._pseudo(mn, a, pc, need, ev)

    def _pseudo(self, mn, a, pc, need, ev):
        reg, enc = self._reg, self._enc
        sign_pseudos = {"fmv": "fsgnj", "fneg": "fsgnjn", "fabs": "fsgnjx"}
        base, _, precision = mn.partition(".")
        if base in sign_pseudos and precision in ("s", "d"):
            need(2)
            form = ins.FP_FORMS[f"{sign_pseudos[base]}.{precision}"]
            src = self._freg(a[1])
            return [self._fp_word(form, self._freg(a[0]), src, src, 0, form.f3)]
        if base in ("fgt", "fge") and precision in ("s", "d"):
            need(3)
            form = ins.FP_FORMS[f"{'flt' if base == 'fgt' else 'fle'}.{precision}"]
            return [self._fp_word(form, reg(a[0]), self._freg(a[2]), self._freg(a[1]), 0, form.f3)]
        if mn == "nop":
            need(0)
            return [enc("addi")]
        if mn == "ret":
            need(0)
            return [enc("jalr", rs1=1)]
        if mn == "mv":
            need(2)
            return [enc("addi", rd=reg(a[0]), rs1=reg(a[1]))]
        if mn == "not":
            need(2)
            return [enc("xori", rd=reg(a[0]), rs1=reg(a[1]), imm=-1)]
        if mn == "neg":
            need(2)
            return [enc("sub", rd=reg(a[0]), rs2=reg(a[1]))]
        if mn == "seqz":
            need(2)
            return [enc("sltiu", rd=reg(a[0]), rs1=reg(a[1]), imm=1)]
        if mn == "snez":
            need(2)
            return [enc("sltu", rd=reg(a[0]), rs2=reg(a[1]))]
        if mn == "sltz":
            need(2)
            return [enc("slt", rd=reg(a[0]), rs1=reg(a[1]))]
        if mn == "sgtz":
            need(2)
            return [enc("slt", rd=reg(a[0]), rs2=reg(a[1]))]
        zero_branches = {"beqz": ("beq", False), "bnez": ("bne", False), "bgez": ("bge", False),
                         "bltz": ("blt", False), "blez": ("bge", True), "bgtz": ("blt", True)}
        if mn in zero_branches:
            need(2)
            name, swap = zero_branches[mn]
            rs = reg(a[0])
            rs1, rs2 = (0, rs) if swap else (rs, 0)
            return [enc(name, rs1=rs1, rs2=rs2, imm=ev(a[1]) - pc)]
        swapped = {"bgt": "blt", "ble": "bge", "bgtu": "bltu", "bleu": "bgeu"}
        if mn in swapped:
            need(3)
            return [enc(swapped[mn], rs1=reg(a[1]), rs2=reg(a[0]), imm=ev(a[2]) - pc)]
        if mn == "j":
            need(1)
            return [enc("jal", imm=ev(a[0]) - pc)]
        if mn == "jr":
            need(1)
            return [enc("jalr", rs1=reg(a[0]))]
        if mn == "li":
            need(2)
            rd = reg(a[0])
            literal = self._literal(a[1])
            if literal is not None and -2048 <= literal <= 2047:
                return [enc("addi", rd=rd, imm=literal)]
            value = sign_extend((literal if literal is not None else ev(a[1])) & MASK32, 32)
            return [
                enc("lui", rd=rd, imm=((value + 0x800) >> 12) & 0xFFFFF),
                enc("addi", rd=rd, rs1=rd, imm=sign_extend(value & 0xFFF, 12)),
            ]
        if mn in ("la", "lla"):
            need(2)
            rd = reg(a[0])
            off = ev(a[1]) - pc
            return [
                enc("auipc", rd=rd, imm=((off + 0x800) >> 12) & 0xFFFFF),
                enc("addi", rd=rd, rs1=rd, imm=sign_extend(off & 0xFFF, 12)),
            ]
        if mn in ("call", "tail"):
            need(1)
            link = 1 if mn == "call" else 0
            scratch = 1 if mn == "call" else 6
            off = ev(a[0]) - pc
            return [
                enc("auipc", rd=scratch, imm=((off + 0x800) >> 12) & 0xFFFFF),
                enc("jalr", rd=link, rs1=scratch, imm=sign_extend(off & 0xFFF, 12)),
            ]
        raise AssemblerError(f"instruccion no soportada: {mn}")


def assemble(text):
    return _Assembler(text.lstrip("﻿")).run()
