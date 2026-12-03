"""RV32C. Cada lista de bits va del bit menos significativo al más significativo.

El mismo formato se usa al ensamblar y al decodificar. La CPU ejecuta la
operación base, conservando el tamaño y el mnemónico de la instrucción.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Immediate:
    bits: tuple
    shift: int = 0
    signed: bool = False


CI = Immediate((2, 3, 4, 5, 6, 12), signed=True)
SHAMT = Immediate((2, 3, 4, 5, 6))
JUMP = Immediate((3, 4, 5, 11, 2, 7, 6, 9, 10, 8, 12), 1, True)
BRANCH = Immediate((3, 4, 10, 11, 2, 5, 6, 12), 1, True)
WORD = Immediate((6, 10, 11, 12, 5), 2)
DOUBLE = Immediate((10, 11, 12, 5, 6), 3)
LWSP = Immediate((4, 5, 6, 12, 2, 3), 2)
LDSP = Immediate((5, 6, 12, 2, 3, 4), 3)
SWSP = Immediate((9, 10, 11, 12, 7, 8), 2)
SDSP = Immediate((10, 11, 12, 7, 8, 9), 3)
SP16 = Immediate((6, 2, 5, 3, 4, 12), 4, True)
SP4 = Immediate((6, 5, 11, 12, 7, 8, 9, 10), 2)

# Posición, ancho y primer registro de cada campo.
REG = {'rd': (7, 5, 0), 'rs': (2, 5, 0),
       'rx': (7, 3, 8), 'ry': (2, 3, 8)}


@dataclass(frozen=True)
class Form:
    fixed: int
    args: str
    operation: str
    fmt: str
    # rd, rs1 y rs2 de la operación expandida
    registers: tuple
    immediate: Immediate = None


FORMS = {
    'nop': Form(0x0001, '', 'addi', 'I', (0, 0, 0)),
    'ebreak': Form(0x9002, '', 'ebreak', 'I', (0, 0, 0)),
    'jr': Form(0x8002, 'rd', 'jalr', 'I', (0, 'rd', 0)),
    'jalr': Form(0x9002, 'rd', 'jalr', 'I', (1, 'rd', 0)),
    'mv': Form(0x8002, 'rd rs', 'add', 'R', ('rd', 0, 'rs')),
    'add': Form(0x9002, 'rd rs', 'add', 'R', ('rd', 'rd', 'rs')),
    'addi16sp': Form(0x6101, 'sp imm', 'addi', 'I', (2, 2, 0), SP16),
    'addi4spn': Form(0x0000, 'ry sp imm', 'addi', 'I', ('ry', 2, 0), SP4),
    'addi': Form(0x0001, 'rd imm', 'addi', 'I', ('rd', 'rd', 0), CI),
    'li': Form(0x4001, 'rd imm', 'addi', 'I', ('rd', 0, 0), CI),
    'lui': Form(0x6001, 'rd imm', 'lui', 'U', ('rd', 0, 0), CI),
    'slli': Form(0x0002, 'rd imm', 'slli', 'I', ('rd', 'rd', 0), SHAMT),
    'srli': Form(0x8001, 'rx imm', 'srli', 'I', ('rx', 'rx', 0), SHAMT),
    'srai': Form(0x8401, 'rx imm', 'srai', 'I', ('rx', 'rx', 0), SHAMT),
    'andi': Form(0x8801, 'rx imm', 'andi', 'I', ('rx', 'rx', 0), CI),
    'j': Form(0xa001, 'target', 'jal', 'J', (0, 0, 0), JUMP),
    'jal': Form(0x2001, 'target', 'jal', 'J', (1, 0, 0), JUMP),
    'beqz': Form(0xc001, 'rx target', 'beq', 'B', (0, 'rx', 0), BRANCH),
    'bnez': Form(0xe001, 'rx target', 'bne', 'B', (0, 'rx', 0), BRANCH),
}
for n, op in enumerate(('sub', 'xor', 'or', 'and')):
    FORMS[op] = Form(0x8c01 + (n << 5), 'rx ry', op, 'R', ('rx', 'rx', 'ry'))
for op, funct, wide, store in (
        ('fld', 1, True, False), ('lw', 2, False, False), ('flw', 3, False, False),
        ('fsd', 5, True, True), ('sw', 6, False, True), ('fsw', 7, False, True)):
    fp = 'f' if op.startswith('f') else ''
    FORMS[op] = Form(funct << 13, fp + 'ry mem', op, 'S' if store else 'I',
                     (0, 'rx', 'ry') if store else ('ry', 'rx', 0), DOUBLE if wide else WORD)
    field = 'rs' if store else 'rd'
    offset = (SDSP if wide else SWSP) if store else (LDSP if wide else LWSP)
    FORMS[op + 'sp'] = Form((funct << 13) | 2, fp + field + ' memsp', op, 'S' if store else 'I',
                            (0, 2, field) if store else (field, 2, 0), offset)


def reg_fields(form):
    for arg in form.args.split():
        field = 'rx' if arg == 'mem' else arg.removeprefix('f')
        if field in REG:
            yield field


def mask(form):
    variable = 0
    for field in reg_fields(form):
        start, width, _ = REG[field]
        variable |= ((1 << width) - 1) << start
    if form.immediate:
        variable |= sum(1 << bit for bit in form.immediate.bits)
    return 0xffff ^ variable


# Los patrones más específicos (NOP, JR, ADDI16SP, EBREAK) tienen prioridad.
PATTERNS = sorted(((mask(f), name, f) for name, f in FORMS.items()),
                  key=lambda item: item[0].bit_count(), reverse=True)


def validate(name, fields, imm):
    if name in ('addi4spn', 'addi16sp', 'lui') and imm == 0:
        raise ValueError('el inmediato debe ser distinto de cero')
    if name in ('jr', 'jalr', 'lwsp') and fields['rd'] == 0:
        raise ValueError('registro x0 reservado')
    if name in ('mv', 'add') and fields['rs'] == 0:
        raise ValueError('el segundo registro debe ser distinto de x0')
    if name == 'lui' and fields['rd'] == 2:
        raise ValueError('c.lui no admite sp')


def unpack(word):
    for fixed_mask, name, form in PATTERNS:
        if word & fixed_mask != form.fixed:
            continue
        fields = {}
        for field in reg_fields(form):
            start, width, base = REG[field]
            fields[field] = ((word >> start) & ((1 << width) - 1)) + base
        imm = 0
        layout = form.immediate
        if layout:
            for n, bit in enumerate(layout.bits):
                imm |= ((word >> bit) & 1) << n
            if layout.signed and imm & (1 << (len(layout.bits) - 1)):
                imm -= 1 << len(layout.bits)
            imm <<= layout.shift
        validate(name, fields, imm)
        return name, form, fields, imm
    raise ValueError('instrucción comprimida reservada')


def encode(name, args, assembler, pc):
    form = FORMS.get(name)
    if form is None:
        raise ValueError('instrucción comprimida desconocida')
    tokens = form.args.split()
    if len(tokens) != len(args):
        raise ValueError(f'c.{name} espera {len(tokens)} operandos')
    word, imm, fields = form.fixed, 0, {}
    for token, arg in zip(tokens, args):
        if token in ('imm', 'target'):
            imm = assembler._eval(arg, pc)
            if token == 'target' and assembler._literal(arg) is None:
                imm = imm - pc if assembler.final else 0
        elif token in ('mem', 'memsp'):
            imm, base = assembler._mem(arg, pc)
            if token == 'mem':
                fields['rx'] = base
            elif base != 2:
                raise ValueError('se requiere una dirección relativa a sp')
        elif token == 'sp':
            if assembler._reg(arg) != 2:
                raise ValueError('se requiere sp')
        else:
            fields[token.removeprefix('f')] = (assembler._freg if token.startswith('f') else assembler._reg)(arg)
    for field, reg in fields.items():
        start, width, base = REG[field]
        if not base <= reg < base + (1 << width):
            raise ValueError('se requiere un registro entre 8 y 15')
        word |= (reg - base) << start
    if name == 'lui' and 0xfffe0 <= imm <= 0xfffff:
        imm -= 1 << 20
    layout = form.immediate
    if layout:
        scaled = imm >> layout.shift
        limit = 1 << (len(layout.bits) - int(layout.signed))
        if scaled << layout.shift != imm or not (-limit if layout.signed else 0) <= scaled < limit:
            raise ValueError(f'inmediato fuera de rango o desalineado: {imm}')
        for n, bit in enumerate(layout.bits):
            word |= ((scaled >> n) & 1) << bit
    if assembler.final:
        validate(name, fields, imm)
    return word
