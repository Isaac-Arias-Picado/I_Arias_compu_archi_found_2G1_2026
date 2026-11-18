import unittest

from core.memory import Memory
from isa.assembler import AssemblerError, assemble
from isa.decoder import decode

CLANG_STYLE = """
        .text
        .globl  main
main:
        addi    sp, sp, -16
        sw      ra, 12(sp)
        li      a0, 5
        li      a1, 0x12345
        lui     a2, %hi(arr)
        addi    a2, a2, %lo(arr)
        lw      a3, 0(a2)
.Lpcrel_hi0:
        auipc   a4, %pcrel_hi(arr)
        addi    a4, a4, %pcrel_lo(.Lpcrel_hi0)
loop:
        addi    a0, a0, -1
        bnez    a0, loop
        call    helper
        ret
helper:
        j       main
        .section .data
arr:
        .word   7, 8
"""

GCC_STYLE = """
.LC0:
        .string "Suma: "
main:
        addi    sp,sp,-32
        lla     a1,.LC0
        li      a5,9
        ble     a4,a5,.L10
        seqz    a5,a5
        andi    a5,a5,0xff
        sltu    a5,a5,a4
.L10:
        jr      ra
"""


def words(program):
    return [decode(w) for _, w, _ in program.listing]


class EncodingTests(unittest.TestCase):
    def assemble_one(self, line):
        return assemble(line).listing[0][1]

    def test_known_encodings(self):
        self.assertEqual(self.assemble_one("add gp, ra, sp"), 0x002081B3)
        self.assertEqual(self.assemble_one("lw t0, 8(sp)"), 0x00812283)
        self.assertEqual(self.assemble_one("sw t0, 12(sp)"), 0x00512623)
        self.assertEqual(self.assemble_one("beq ra, sp, 8"), 0x00208463)
        self.assertEqual(self.assemble_one("jal ra, 16"), 0x010000EF)
        self.assertEqual(self.assemble_one("lui t0, 0x12345"), 0x123452B7)
        self.assertEqual(self.assemble_one("srai ra, ra, 2"), 0x4020D093)
        self.assertEqual(self.assemble_one("mul gp, ra, sp"), 0x022081B3)
        self.assertEqual(self.assemble_one("addi sp, sp, -16"), 0xFF010113)
        self.assertEqual(self.assemble_one("ret"), 0x00008067)


class ProgramTests(unittest.TestCase):
    def test_clang_style(self):
        p = assemble(CLANG_STYLE)
        d = words(p)
        self.assertEqual(p.entry, 0)
        self.assertEqual(p.symbols["arr"], p.data_base)
        self.assertEqual(p.data, (7).to_bytes(4, "little") + (8).to_bytes(4, "little"))
        lui, addi = d[3], d[4]
        self.assertEqual((lui.name, addi.name), ("lui", "addi"))
        self.assertEqual(lui.imm + addi.imm, 0x12345)
        hi, lo = d[5], d[6]
        self.assertEqual(hi.imm + lo.imm, p.symbols["arr"])
        auipc, addi2 = d[8], d[9]
        self.assertEqual((auipc.name, addi2.name), ("auipc", "addi"))
        self.assertEqual(p.listing[8][0] + auipc.imm + addi2.imm, p.symbols["arr"])
        loop_branch = next(i for i in d if i.name == "bne")
        self.assertEqual(loop_branch.imm, -4)

    def test_call_and_jump(self):
        p = assemble(CLANG_STYLE)
        idx = next(i for i, (_, _, s) in enumerate(p.listing) if s.startswith("call"))
        call_pc = p.listing[idx][0]
        auipc, jalr = decode(p.listing[idx][1]), decode(p.listing[idx + 1][1])
        self.assertEqual(call_pc + auipc.imm + jalr.imm, p.symbols["helper"])
        j = decode(p.listing[-1][1])
        self.assertEqual((j.name, j.rd, p.listing[-1][0] + j.imm), ("jal", 0, p.symbols["main"]))

    def test_gcc_style(self):
        p = assemble(GCC_STYLE)
        self.assertEqual((p.symbols[".LC0"], p.entry), (0, 8))
        names = [i.name for i in words(p)]
        self.assertEqual(
            names,
            ["addi", "auipc", "addi", "addi", "bge", "sltiu", "andi", "sltu", "jalr"],
        )
        self.assertEqual(p.text[:7], b"Suma: \x00")

    def test_gcc_label_target(self):
        p = assemble(GCC_STYLE)
        d = words(p)
        auipc, addi = d[1], d[2]
        self.assertEqual(p.listing[1][0] + auipc.imm + addi.imm, p.symbols[".LC0"])
        ble = d[4]
        self.assertEqual((ble.rs1, ble.rs2), (15, 14))
        self.assertEqual(p.listing[4][0] + ble.imm, p.symbols[".L10"])

    def test_data_directives(self):
        p = assemble('''
            .data
            .string "hi\\n"
            .byte 1, 2
            .half 0x1234
            .zero 3
            .align 2
            .word 0xdeadbeef
        ''')
        self.assertEqual(p.data[:4], b"hi\n\x00")
        self.assertEqual(p.data[4:6], bytes([1, 2]))
        self.assertEqual(p.data[6:8], (0x1234).to_bytes(2, "little"))
        self.assertEqual(p.data[8:11], bytes(3))
        self.assertEqual(p.data[12:16], (0xDEADBEEF).to_bytes(4, "little"))

    def test_load_into_memory(self):
        p = assemble(CLANG_STYLE)
        m = Memory(1024)
        p.load_into(m)
        self.assertEqual(m.read(0, 4), p.listing[0][1])
        self.assertEqual(m.read(p.symbols["arr"], 4), 7)


class AlignmentTests(unittest.TestCase):
    FILTERED = """
main:
        ret
msg:
        .asciz  "RISC-V"
val:
        .word   5
flag:
        .byte   1
half:
        .half   7
big:
        .double 1.5
tail:
        .byte   2
"""

    def test_natural_alignment_of_data(self):
        p = assemble(self.FILTERED)
        s = p.symbols
        self.assertEqual((s["msg"], s["val"], s["flag"], s["half"], s["big"]), (4, 12, 16, 18, 24))
        self.assertEqual(s["val"] % 4, 0)
        self.assertEqual(s["half"] % 2, 0)
        self.assertEqual(s["big"] % 8, 0)

    def test_values_stay_at_their_labels(self):
        p = assemble(self.FILTERED)
        s = p.symbols
        self.assertEqual(p.text[s["val"]:s["val"] + 4], (5).to_bytes(4, "little"))
        self.assertEqual(p.text[s["half"]:s["half"] + 2], (7).to_bytes(2, "little"))
        self.assertEqual(p.text[s["msg"]:s["msg"] + 7], b"RISC-V\x00")

    def test_bytes_and_strings_are_not_aligned(self):
        p = assemble('a:\n .byte 1\nb:\n .byte 2\nc:\n .string "x"\nd:\n .byte 3\n')
        self.assertEqual([p.symbols[k] for k in "abcd"], [0, 1, 2, 4])

    def test_instruction_after_data_is_aligned(self):
        p = assemble('.string "abc"\nmain:\n nop\n')
        self.assertEqual((p.symbols["main"], p.entry), (4, 4))

    def test_data_section_alignment(self):
        p = assemble(".data\n.byte 1\nx:\n.word 9\ny:\n.double 2.0\n")
        self.assertEqual(p.symbols["x"] - p.data_base, 4)
        self.assertEqual(p.symbols["y"] - p.data_base, 8)

    def test_byte_order_mark_is_ignored(self):
        p = assemble("\ufeffmain:\n        nop\n")
        self.assertEqual((p.entry, len(p.listing)), (0, 1))


class ErrorTests(unittest.TestCase):
    def test_errors(self):
        for source in (
            "foo x1, x2",
            "addi a0, a0, 5000",
            "beq a0, a1, nowhere",
            "lw a0, a1",
            "x:\nx:\n nop",
            "add a0, a1",
            ".bogus 1",
        ):
            with self.subTest(source=source):
                with self.assertRaises(AssemblerError):
                    assemble(source)


if __name__ == "__main__":
    unittest.main()
