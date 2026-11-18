import unittest

from core.alu import alu, branch_taken
from core.memory import Memory, MemoryAccessError
from core.registers import RegisterFile
from isa.decoder import DecodeError, decode


class DecoderTests(unittest.TestCase):
    def test_addi(self):
        i = decode(0x00500093)
        self.assertEqual((i.name, i.rd, i.rs1, i.imm), ("addi", 1, 0, 5))

    def test_addi_negative(self):
        self.assertEqual(decode(0xFFF00093).imm, -1)

    def test_add_sub(self):
        self.assertEqual(decode(0x002081B3).name, "add")
        self.assertEqual(decode(0x402081B3).name, "sub")

    def test_load_store(self):
        lw = decode(0x00812283)
        self.assertEqual((lw.name, lw.rd, lw.rs1, lw.imm), ("lw", 5, 2, 8))
        sw = decode(0x00512623)
        self.assertEqual((sw.name, sw.rs1, sw.rs2, sw.imm), ("sw", 2, 5, 12))

    def test_branch_jump_upper(self):
        beq = decode(0x00208463)
        self.assertEqual((beq.name, beq.rs1, beq.rs2, beq.imm), ("beq", 1, 2, 8))
        jal = decode(0x010000EF)
        self.assertEqual((jal.name, jal.rd, jal.imm), ("jal", 1, 16))
        lui = decode(0x123452B7)
        self.assertEqual((lui.name, lui.rd, lui.imm), ("lui", 5, 0x12345000))

    def test_shifts_and_mul(self):
        self.assertEqual(decode(0x00209093).name, "slli")
        self.assertEqual(decode(0x4020D093).name, "srai")
        self.assertEqual(decode(0x022081B3).name, "mul")

    def test_invalid(self):
        with self.assertRaises(DecodeError):
            decode(0xFFFFFFFF)


class AluTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(alu("add", 0xFFFFFFFF, 1), 0)
        self.assertEqual(alu("sub", 0, 1), 0xFFFFFFFF)
        self.assertEqual(alu("sra", 0x80000000, 4), 0xF8000000)
        self.assertEqual(alu("srl", 0x80000000, 4), 0x08000000)
        self.assertEqual(alu("slt", 0xFFFFFFFF, 0), 1)
        self.assertEqual(alu("sltu", 0xFFFFFFFF, 0), 0)

    def test_mul_div(self):
        self.assertEqual(alu("mulh", 0xFFFFFFFF, 0xFFFFFFFF), 0)
        self.assertEqual(alu("mulhu", 0xFFFFFFFF, 0xFFFFFFFF), 0xFFFFFFFE)
        self.assertEqual(alu("div", 0xFFFFFFF9, 2), 0xFFFFFFFD)
        self.assertEqual(alu("rem", 0xFFFFFFF9, 2), 0xFFFFFFFF)
        self.assertEqual(alu("div", 5, 0), 0xFFFFFFFF)
        self.assertEqual(alu("rem", 5, 0), 5)
        self.assertEqual(alu("div", 0x80000000, 0xFFFFFFFF), 0x80000000)
        self.assertEqual(alu("rem", 0x80000000, 0xFFFFFFFF), 0)

    def test_branch(self):
        self.assertTrue(branch_taken("blt", 0xFFFFFFFF, 0))
        self.assertFalse(branch_taken("bltu", 0xFFFFFFFF, 0))


class StorageTests(unittest.TestCase):
    def test_x0_is_zero(self):
        r = RegisterFile()
        r.write(0, 99)
        r.write(5, -1)
        self.assertEqual((r.read(0), r.read(5)), (0, 0xFFFFFFFF))

    def test_memory_little_endian(self):
        m = Memory(16)
        m.write(0, 4, 0x11223344)
        self.assertEqual(m.read(0, 1), 0x44)
        self.assertEqual(m.read(2, 2), 0x1122)

    def test_memory_errors(self):
        m = Memory(16)
        with self.assertRaises(MemoryAccessError):
            m.read(2, 4)
        with self.assertRaises(MemoryAccessError):
            m.write(16, 4, 0)


if __name__ == "__main__":
    unittest.main()
