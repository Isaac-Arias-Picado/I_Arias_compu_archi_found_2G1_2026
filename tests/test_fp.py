import math
import struct
import unittest

from core import fpu
from core.fregisters import FloatRegisterFile
from cpu.uniciclo import Uniciclo
from isa.assembler import AssemblerError, assemble
from isa.decoder import decode
from isa.disasm import format_instruction
from isa.instructions import FP_FORMS


def word(line):
    return assemble(line).listing[0][1]


def single(x):
    return int.from_bytes(struct.pack("<f", x), "little")


def double(x):
    return int.from_bytes(struct.pack("<d", x), "little")


def compute(name, a=0, b=0, c=0, rm=0):
    return fpu.compute(FP_FORMS[name], a, b, c, rm)


class EncodingTests(unittest.TestCase):
    def test_known_encodings(self):
        self.assertEqual(word("flw fa5, 0(a5)"), 0x0007A787)
        self.assertEqual(word("fadd.s fa0, fa0, fa1"), 0x00B57553)
        self.assertEqual(word("fadd.d fa0, fa0, fa1"), 0x02B57553)
        self.assertEqual(word("fmadd.s fa0, fa1, fa2, fa3"), 0x68C5F543)
        self.assertEqual(word("fcvt.w.s a0, fa0, rtz"), 0xC0051553)

    def test_roundtrip_through_disassembler(self):
        lines = [
            "flw fa5, 8(a0)", "fld fa4, -16(sp)", "fsw fa0, 4(a1)", "fsd fs0, 24(sp)",
            "fadd.s fa0, fa1, fa2", "fsub.d ft0, ft1, ft2", "fmul.s fa0, fa0, fa0, rtz",
            "fdiv.d fa0, fa1, fa2", "fsqrt.s fa0, fa1", "fsgnj.s fa0, fa1, fa2",
            "fsgnjn.d fa0, fa1, fa2", "fsgnjx.s fa0, fa1, fa2", "fmin.s fa0, fa1, fa2",
            "fmax.d fa0, fa1, fa2", "feq.s a0, fa0, fa1", "flt.d a1, fa2, fa3",
            "fle.s a2, fa4, fa5", "fclass.d a0, fa0", "fcvt.w.d a0, fa0, rdn",
            "fcvt.wu.s a0, fa1", "fcvt.s.w fa0, a0", "fcvt.d.w fa0, a0", "fcvt.d.wu fa0, a0",
            "fcvt.s.d fa0, fa1", "fcvt.d.s fa0, fa1", "fmv.x.w a0, fa0", "fmv.w.x fa0, a0",
            "fmadd.d fa0, fa1, fa2, fa3", "fmsub.s fa0, fa1, fa2, fa3",
            "fnmsub.d fa0, fa1, fa2, fa3", "fnmadd.s fa0, fa1, fa2, fa3, rup",
        ]
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(format_instruction(decode(word(line))), line)

    def test_pseudoinstructions(self):
        self.assertEqual(word("fmv.s fa0, fa1"), word("fsgnj.s fa0, fa1, fa1"))
        self.assertEqual(word("fneg.d fa0, fa1"), word("fsgnjn.d fa0, fa1, fa1"))
        self.assertEqual(word("fabs.s fa0, fa1"), word("fsgnjx.s fa0, fa1, fa1"))
        self.assertEqual(word("fgt.s a0, fa0, fa1"), word("flt.s a0, fa1, fa0"))
        self.assertEqual(word("fge.d a0, fa0, fa1"), word("fle.d a0, fa1, fa0"))

    def test_assembler_errors(self):
        for source in ("fadd.s fa0, fa1", "fadd.s a0, fa1, fa2", "feq.s a0, fa0, fa1, rtz",
                       "flw fa0, 4096(a0)", "fadd.s fa0, fa1, fa2, bogus"):
            with self.subTest(source=source):
                with self.assertRaises(AssemblerError):
                    assemble(source)


class FpuTests(unittest.TestCase):
    def test_arithmetic_single(self):
        self.assertEqual(compute("fadd.s", single(1.5), single(2.25)), single(3.75))
        self.assertEqual(compute("fmul.s", single(1e30), single(1e30)), 0x7F800000)
        self.assertEqual(compute("fdiv.s", single(1.0), single(3.0)), single(1.0 / 3.0))
        self.assertEqual(compute("fsqrt.s", single(2.0)), single(math.sqrt(2.0)))

    def test_arithmetic_double(self):
        self.assertEqual(compute("fsub.d", double(0.1), double(0.3)), double(0.1 - 0.3))
        self.assertEqual(compute("fdiv.d", double(1e308), double(1e-10)), 0x7FF0000000000000)

    def test_special_values(self):
        self.assertEqual(compute("fdiv.s", single(1.0), single(0.0)), 0x7F800000)
        self.assertEqual(compute("fdiv.s", single(-1.0), single(0.0)), 0xFF800000)
        self.assertEqual(compute("fdiv.d", double(1.0), double(-0.0)), 0xFFF0000000000000)
        self.assertEqual(compute("fdiv.s", single(0.0), single(0.0)), fpu.NAN_S)
        self.assertEqual(compute("fsub.s", 0x7F800000, 0x7F800000), fpu.NAN_S)
        self.assertEqual(compute("fsqrt.d", double(-1.0)), fpu.NAN_D)
        self.assertEqual(compute("fsqrt.d", double(-0.0)), double(-0.0))

    def test_fused(self):
        self.assertEqual(compute("fmadd.d", double(2.0), double(3.0), double(4.0)), double(10.0))
        self.assertEqual(compute("fmsub.d", double(2.0), double(3.0), double(4.0)), double(2.0))
        self.assertEqual(compute("fnmsub.d", double(2.0), double(3.0), double(4.0)), double(-2.0))
        self.assertEqual(compute("fnmadd.d", double(2.0), double(3.0), double(4.0)), double(-10.0))
        x = 1.0 + 2.0 ** -30
        self.assertEqual(compute("fmadd.d", double(x), double(x), double(-1.0 - 2.0 ** -29)), double(2.0 ** -60))

    def test_compare(self):
        nan = fpu.NAN_S
        self.assertEqual(compute("feq.s", single(1.0), single(1.0)), 1)
        self.assertEqual(compute("flt.s", single(1.0), single(2.0)), 1)
        self.assertEqual(compute("fle.s", single(2.0), single(2.0)), 1)
        self.assertEqual(compute("feq.s", nan, nan), 0)
        self.assertEqual(compute("flt.s", nan, single(1.0)), 0)
        self.assertEqual(compute("feq.d", double(0.0), double(-0.0)), 1)

    def test_min_max(self):
        self.assertEqual(compute("fmin.s", single(1.0), single(2.0)), single(1.0))
        self.assertEqual(compute("fmax.s", single(1.0), single(2.0)), single(2.0))
        self.assertEqual(compute("fmin.s", fpu.NAN_S, single(2.0)), single(2.0))
        self.assertEqual(compute("fmax.s", single(3.0), fpu.NAN_S), single(3.0))
        self.assertEqual(compute("fmin.s", fpu.NAN_S, fpu.NAN_S), fpu.NAN_S)
        self.assertEqual(compute("fmin.d", double(0.0), double(-0.0)), double(-0.0))
        self.assertEqual(compute("fmax.d", double(-0.0), double(0.0)), double(0.0))

    def test_sign_injection(self):
        self.assertEqual(compute("fsgnj.s", single(2.0), single(-1.0)), single(-2.0))
        self.assertEqual(compute("fsgnjn.s", single(2.0), single(-1.0)), single(2.0))
        self.assertEqual(compute("fsgnjx.s", single(-2.0), single(-1.0)), single(2.0))
        self.assertEqual(compute("fsgnj.d", double(2.0), double(-0.0)), double(-2.0))

    def test_classify(self):
        cases = {
            0xFF800000: 1 << 0, single(-1.0): 1 << 1, 0x80000001: 1 << 2, single(-0.0): 1 << 3,
            single(0.0): 1 << 4, 0x00000001: 1 << 5, single(1.0): 1 << 6, 0x7F800000: 1 << 7,
            0x7F800001: 1 << 8, 0x7FC00000: 1 << 9,
        }
        for bits, expected in cases.items():
            with self.subTest(bits=hex(bits)):
                self.assertEqual(compute("fclass.s", bits), expected)
        self.assertEqual(compute("fclass.d", double(-math.inf)), 1)

    def test_float_to_int_rounding_modes(self):
        table = {
            2.5: (2, 2, 2, 3, 3),
            -2.5: (-2, -2, -3, -2, -3),
            1.7: (2, 1, 1, 2, 2),
            -1.7: (-2, -1, -2, -1, -2),
        }
        for value, expected in table.items():
            for rm, want in enumerate(expected):
                with self.subTest(value=value, rm=rm):
                    self.assertEqual(compute("fcvt.w.s", single(value), rm=rm), want & 0xFFFFFFFF)

    def test_float_to_int_saturation(self):
        self.assertEqual(compute("fcvt.w.s", single(3e9), rm=1), 0x7FFFFFFF)
        self.assertEqual(compute("fcvt.w.s", single(-3e9), rm=1), 0x80000000)
        self.assertEqual(compute("fcvt.w.s", fpu.NAN_S, rm=1), 0x7FFFFFFF)
        self.assertEqual(compute("fcvt.wu.s", single(-5.0), rm=1), 0)
        self.assertEqual(compute("fcvt.wu.s", single(3e9), rm=1), 3000000000)
        self.assertEqual(compute("fcvt.wu.d", double(1e12), rm=1), 0xFFFFFFFF)

    def test_int_to_float(self):
        self.assertEqual(compute("fcvt.s.w", 0xFFFFFFFF), single(-1.0))
        self.assertEqual(compute("fcvt.s.wu", 0xFFFFFFFF), single(4294967296.0))
        self.assertEqual(compute("fcvt.d.w", 0x80000000), double(-2147483648.0))
        self.assertEqual(compute("fcvt.d.wu", 0xFFFFFFFF), double(4294967295.0))

    def test_precision_conversion(self):
        self.assertEqual(compute("fcvt.d.s", single(1.5)), double(1.5))
        self.assertEqual(compute("fcvt.s.d", double(0.1)), single(0.1))
        self.assertEqual(compute("fcvt.s.d", double(1e300)), 0x7F800000)
        self.assertEqual(compute("fcvt.s.d", double(-1e300)), 0xFF800000)
        self.assertEqual(compute("fcvt.s.d", double(math.nan)), fpu.NAN_S)

    def test_moves(self):
        self.assertEqual(compute("fmv.x.w", single(-1.5)), single(-1.5))
        self.assertEqual(compute("fmv.w.x", 0x40490FDB), 0x40490FDB)

    def test_nan_boxing(self):
        f = FloatRegisterFile()
        f.write_single(1, single(1.5))
        self.assertEqual(f.read_double(1) >> 32, 0xFFFFFFFF)
        self.assertEqual(f.read_single(1), single(1.5))
        f.write_double(2, double(1.5))
        self.assertEqual(f.read_single(2), fpu.NAN_S)


PROGRAM_SINGLE = """
main:
        la      a1, vals
        flw     fa0, 0(a1)
        flw     fa1, 4(a1)
        fadd.s  fa2, fa0, fa1
        fsw     fa2, 8(a1)
        fcvt.w.s a0, fa2, rtz
        fcvt.w.s a2, fa2
        ret
        .data
vals:
        .float  1.5, 2.25, 0.0
"""

PROGRAM_DOUBLE = """
main:
        la      a1, vals
        fld     fa0, 0(a1)
        fld     fa1, 8(a1)
        fmul.d  fa2, fa0, fa1
        fsd     fa2, 16(a1)
        fcvt.s.d fa3, fa2
        fmv.x.w a0, fa3
        flt.d   a2, fa0, fa1
        fclass.d a3, fa2
        ret
        .data
        .align  3
vals:
        .double 1.5, 4.0, 0.0
"""

PROGRAM_LOOP = """
main:
        la      a1, vec
        li      a2, 4
        fmv.w.x fa0, zero
loop:
        flw     fa1, 0(a1)
        fadd.s  fa0, fa0, fa1
        addi    a1, a1, 4
        addi    a2, a2, -1
        bnez    a2, loop
        fcvt.w.s a0, fa0
        ret
        .data
vec:
        .float  1.5, 2.5, 3.0, 4.0
"""


def run(source):
    cpu = Uniciclo(assemble(source))
    cpu.run()
    return cpu


class ExecutionTests(unittest.TestCase):
    def test_single_program(self):
        cpu = run(PROGRAM_SINGLE)
        self.assertIsNone(cpu.fault)
        self.assertEqual(cpu.exit_code, 3)
        self.assertEqual(cpu.regs.read(12), 4)
        stored = cpu.memory.read(cpu.program.symbols["vals"] + 8, 4)
        self.assertEqual(stored, single(3.75))
        self.assertEqual(cpu.fregs.read_single(12), single(3.75))

    def test_double_program(self):
        cpu = run(PROGRAM_DOUBLE)
        self.assertIsNone(cpu.fault)
        self.assertEqual(cpu.exit_code, single(6.0))
        self.assertEqual(cpu.regs.read(12), 1)
        self.assertEqual(cpu.regs.read(13), 1 << 6)
        self.assertEqual(cpu.memory.read(cpu.program.symbols["vals"] + 16, 8), double(6.0))

    def test_loop_program(self):
        cpu = run(PROGRAM_LOOP)
        self.assertIsNone(cpu.fault)
        self.assertEqual(cpu.exit_code, 11)

    def test_active_modules_and_snapshot(self):
        cpu = Uniciclo(assemble("main:\n fadd.s fa0, fa1, fa2\n fmv.x.w a0, fa0\n ret\n"))
        cpu.step()
        snap = cpu.snapshot()
        self.assertEqual(snap["stages"], {"EJECUCION": "fadd.s fa0, fa1, fa2"})
        self.assertTrue({"fpu", "fregfile"} <= set(snap["active_modules"]))
        self.assertNotIn("regfile", snap["active_modules"])
        cpu.step()
        self.assertIn("regfile", cpu.snapshot()["active_modules"])
        self.assertEqual(len(snap["fregs"]), 32)


if __name__ == "__main__":
    unittest.main()
