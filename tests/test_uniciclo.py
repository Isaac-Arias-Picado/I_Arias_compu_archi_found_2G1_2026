import unittest

from cpu.uniciclo import Uniciclo
from isa.assembler import assemble

SUM_LOOP = """
main:
        li      a0, 0
        li      a1, 1
        li      a2, 11
loop:
        add     a0, a0, a1
        addi    a1, a1, 1
        blt     a1, a2, loop
        ret
"""

MEMORY_ACCESS = """
main:
        la      a1, vec
        lw      a2, 0(a1)
        lw      a3, 4(a1)
        add     a0, a2, a3
        sw      a0, 8(a1)
        lb      a4, 12(a1)
        lbu     a5, 12(a1)
        ret
        .data
vec:
        .word   30, 12, 0
        .byte   0xff
"""

CALL = """
main:
        addi    sp, sp, -16
        sw      ra, 12(sp)
        li      a0, 21
        call    twice
        lw      ra, 12(sp)
        addi    sp, sp, 16
        ret
twice:
        add     a0, a0, a0
        ret
"""


def run(source, **kwargs):
    cpu = Uniciclo(assemble(source), **kwargs)
    cpu.run()
    return cpu


class UnicicloTests(unittest.TestCase):
    def test_sum_loop(self):
        cpu = run(SUM_LOOP)
        self.assertEqual(cpu.exit_code, 55)
        self.assertIsNone(cpu.fault)
        self.assertEqual((cpu.cycle, cpu.instructions), (34, 34))
        self.assertEqual(cpu.time_ns, 34 * cpu.cycle_time_ns)

    def test_memory_access(self):
        cpu = run(MEMORY_ACCESS)
        self.assertEqual(cpu.exit_code, 42)
        self.assertEqual(cpu.regs.read(14), 0xFFFFFFFF)
        self.assertEqual(cpu.regs.read(15), 0xFF)
        self.assertEqual(cpu.memory.read(cpu.program.symbols["vec"] + 8, 4), 42)

    def test_call_and_stack(self):
        cpu = run(CALL)
        self.assertEqual(cpu.exit_code, 42)
        self.assertEqual(cpu.regs.read(2), cpu.memory_size)

    def test_ecall_exit(self):
        cpu = run("main:\n li a0, 7\n li a7, 93\n ecall\n li a0, 1\n")
        self.assertEqual(cpu.exit_code, 7)
        self.assertEqual(cpu.instructions, 3)

    def test_m_extension(self):
        cpu = run("main:\n li a1, -7\n li a2, 2\n div a3, a1, a2\n rem a4, a1, a2\n mul a0, a3, a2\n ret\n")
        self.assertEqual((cpu.regs.read(13), cpu.regs.read(14)), (0xFFFFFFFD, 0xFFFFFFFF))
        self.assertEqual(cpu.exit_code, 0xFFFFFFFA)

    def test_x0_and_jalr_alignment(self):
        cpu = run("main:\n li zero, 5\n mv a0, zero\n la t0, end\n addi t0, t0, 1\n jalr zero, 0(t0)\n li a0, 9\nend:\n ret\n")
        self.assertEqual(cpu.exit_code, 0)

    def test_faults(self):
        misaligned = run("main:\n li a1, 2\n lw a0, 0(a1)\n ret\n")
        self.assertIn("desalineado", misaligned.fault)
        out_of_range = run("main:\n li a1, 0\n lui a1, 0x10\n sw a1, 0(a1)\n ret\n")
        self.assertIn("fuera de rango", out_of_range.fault)
        unsupported = run("main:\n li a7, 1\n ecall\n")
        self.assertIn("ecall", unsupported.fault)

    def test_cycle_limit(self):
        cpu = Uniciclo(assemble("main:\n j main\n"))
        cpu.run(max_cycles=50)
        self.assertEqual((cpu.cycle, cpu.fault), (50, "limite de ciclos excedido"))

    def test_step_and_snapshot(self):
        cpu = Uniciclo(assemble(SUM_LOOP))
        cpu.step()
        snap = cpu.snapshot()
        self.assertEqual((snap["cycle"], snap["pc"], snap["instructions"]), (1, 4, 1))
        self.assertEqual(snap["stages"], {"EJECUCION": "addi a0, zero, 0"})
        self.assertIn("alu", snap["active_modules"])
        self.assertEqual(len(snap["regs"]), 32)
        self.assertEqual(len(snap["memory"]), cpu.memory_size)
        cpu.reset()
        self.assertEqual((cpu.cycle, cpu.pc), (0, 0))


if __name__ == "__main__":
    unittest.main()
