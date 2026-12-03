import unittest

from core.memory import Memory, MemoryAccessError
from cpu.multiciclo import Multiciclo
from cpu.pipeline import Pipeline
from cpu.uniciclo import Uniciclo
from isa.assembler import assemble, AssemblerError
from isa.decoder import decode, DecodeError
from isa.disasm import format_instruction


# Bytes en orden de memoria emitidos por el ensamblador integrado de Clang.
VECTORS = """
0100      c.nop
f415      c.addi4spn a3, sp, 748
f037      c.fld fa2, 232(a5)
f056      c.lw a2, 108(a3)
f076      c.flw fa2, 108(a3)
6caf      c.fsd fa1, 216(a4)
f0d6      c.sw a2, 108(a3)
f0f6      c.fsw fa2, 108(a3)
3515      c.addi a0, -19
393c      c.jal -1506
9553      c.li t2, -27
3171      c.addi16sp sp, -192
ad72      c.lui t0, 1048555
f581      c.srli a1, 29
4586      c.srai a2, 17
e59a      c.andi a3, -7
9d8e      c.sub a3, a5
bd8e      c.xor a3, a5
dd8e      c.or a3, a5
fd8e      c.and a3, a5
6dad      c.j 1722
add7      c.beqz a5, -150
dde9      c.bnez a1, 182
de02      c.slli t0, 23
fa32      c.fldsp ft5, 440(sp)
be52      c.lwsp t0, 236(sp)
be72      c.flwsp ft5, 236(sp)
8280      c.jr ra
b283      c.mv t2, a2
0290      c.ebreak
8292      c.jalr t0
b293      c.add t2, a2
16bf      c.fsdsp ft5, 440(sp)
96d7      c.swsp t0, 236(sp)
96f7      c.fswsp ft5, 236(sp)
afa20514  lr.w.aq t0, (a1)
2fa3c51a  sc.w.rl t1, a2, (a1)
2fa5650e  amoswap.w.aqrl a0, t1, (a1)
2fa56500  amoadd.w a0, t1, (a1)
2fa56520  amoxor.w a0, t1, (a1)
2fa56560  amoand.w a0, t1, (a1)
2fa56540  amoor.w a0, t1, (a1)
2fa56580  amomin.w a0, t1, (a1)
2fa565a0  amomax.w a0, t1, (a1)
2fa565c0  amominu.w a0, t1, (a1)
2fa565e0  amomaxu.w a0, t1, (a1)
"""

def processors(source):
    program = assemble(source)
    return (Uniciclo(program), Multiciclo(program), Pipeline(program), Pipeline(program, forwarding=True))


class ExtensionTests(unittest.TestCase):
    def test_clang_encodings_and_disassembly(self):
        for line in VECTORS.strip().splitlines():
            encoded, source = line.split(maxsplit=1)
            with self.subTest(source=source):
                expected = bytes.fromhex(encoded)
                self.assertEqual(assemble(source).text, expected)
                instruction = decode(int.from_bytes(expected, 'little'))
                self.assertEqual(instruction.size, len(expected))
                text = format_instruction(instruction)
                self.assertEqual(text.split()[0], source.split()[0])
                self.assertEqual(assemble(text).text, expected)

    def test_invalid_operands_and_reserved_encodings(self):
        for source in ('c.addi4spn a0, sp, 0', 'c.lw t0, 0(a1)', 'c.sw a0, 2(a1)',
                       'c.lwsp zero, 4(sp)', 'c.srli a0, 32', 'c.j 3', 'lr.w a0, 4(a1)',
                       'sc.w.x a0, a1, (a2)'):
            with self.subTest(source=source), self.assertRaises(AssemblerError):
                assemble(source)
        for word in (0, 0x8002, 0x4002, 0x1020202f):
            with self.subTest(word=word), self.assertRaises(DecodeError):
                decode(word)

    def test_compressed_calls_branches_and_wide_instruction_at_halfword(self):
        source = """
            c.mv s1, ra
            addi a0, zero, 2
            c.jal twice
        after:
            c.addi a0, -1
            c.bnez a0, after
            c.j done
        twice:
            c.slli a0, 1
            c.jr ra
        done:
            c.jr s1
        """
        for cpu in processors(source):
            with self.subTest(cpu=cpu.name):
                self.assertEqual(cpu.program.symbols['after'], 8)
                cpu.run(160)
                self.assertIsNone(cpu.fault)
                self.assertEqual(cpu.exit_code, 0)
                self.assertEqual(cpu.regs.read(1), 8)
                self.assertEqual(cpu.instructions, 15)

    def test_reserved_word_and_floating_point_on_all_processors(self):
        source = """
            c.li a0, 4
            addi a1, zero, 128
            sw a0, 0(a1)
            lr.w t0, (a1)
            c.addi a0, 3
            sc.w t1, a0, (a1)
            lw a0, 0(a1)
            fcvt.s.w ft0, a0
            fadd.s ft1, ft0, ft0
            fcvt.w.s a0, ft1, rtz
            c.jr ra
        """
        for cpu in processors(source):
            with self.subTest(cpu=cpu.name):
                cpu.run(160)
                self.assertIsNone(cpu.fault)
                self.assertEqual(cpu.regs.read(5), 4)
                self.assertEqual(cpu.regs.read(6), 0)
                self.assertEqual(cpu.memory.read(128, 4), 7)
                self.assertEqual(cpu.exit_code, 14)

    def test_all_amo_results_and_dependencies(self):
        for op, expected in [('swap', 3), ('add', 1), ('xor', 0xfffffffd),
                             ('and', 2), ('or', 0xffffffff), ('min', 0xfffffffe),
                             ('max', 3), ('minu', 3), ('maxu', 0xfffffffe)]:
            source = f"""
                addi a1, zero, 128
                c.li a2, -2
                sw a2, 0(a1)
                c.li a2, 3
                amo{op}.w a0, a2, (a1)
                c.addi a0, 2
                c.jr ra
            """
            for cpu in processors(source):
                with self.subTest(cpu=cpu.name, op=op):
                    cpu.run(100)
                    self.assertIsNone(cpu.fault)
                    self.assertEqual(cpu.exit_code, 0)
                    self.assertEqual(cpu.memory.read(128, 4), expected)

    def test_reservation_is_consumed_and_invalidated_on_overlap(self):
        mem = Memory(32)
        self.assertEqual(mem.atomic_word('sc.w', 4, 8), 1)
        mem.atomic_word('lr.w', 4, 0)
        mem.write(8, 1, 255)
        self.assertEqual(mem.atomic_word('sc.w', 4, 8), 0)
        self.assertEqual(mem.atomic_word('sc.w', 4, 99), 1)
        self.assertEqual(mem.atomic_word('lr.w', 4, 0), 8)
        mem.write(5, 1, 0xab)
        self.assertEqual(mem.atomic_word('sc.w', 4, 99), 1)
        self.assertEqual(mem.read(4, 4), 0xab08)
        mem.atomic_word('lr.w', 4, 0)
        self.assertEqual(mem.atomic_word('sc.w', 8, 99), 1)
        self.assertEqual(mem.atomic_word('sc.w', 4, 99), 1)
        with self.assertRaises(MemoryAccessError):
            mem.atomic_word('lr.w', 2, 0)
