import unittest
from pathlib import Path

from cpu.multiciclo import Multiciclo
from cpu.uniciclo import Uniciclo
from isa.assembler import assemble

PROGRAMS = Path(__file__).parent / "programs"


def stages_of(source):
    """Ejecuta la primera instruccion y devuelve las etapas por las que paso."""
    cpu = Multiciclo(assemble(source))
    visited = []
    while cpu.instructions == 0 and not cpu.halted:
        cpu.step()
        visited.append(cpu.current_stage)
    return visited


class MulticicloTests(unittest.TestCase):
    def test_stages_per_instruction(self):
        cases = {
            "lw a0, 0(zero)": ["IF", "ID", "EX", "MEM", "WB"],
            "sw a0, 64(zero)": ["IF", "ID", "EX", "MEM"],
            "add a0, a1, a2": ["IF", "ID", "EX", "WB"],
            "beq a0, a1, 8": ["IF", "ID", "EX"],
        }
        for source, expected in cases.items():
            with self.subTest(source):
                self.assertEqual(stages_of(source), expected)

    def test_register_is_written_only_in_wb(self):
        cpu = Multiciclo(assemble("li a0, 5\nret"))
        for _ in range(3):
            cpu.step()
        self.assertEqual(cpu.regs.read(10), 0)
        cpu.step()
        self.assertEqual(cpu.regs.read(10), 5)

    def test_same_result_as_uniciclo(self):
        for path in sorted(PROGRAMS.glob("*.s")):
            with self.subTest(path.name):
                program = assemble(path.read_text(encoding="utf-8"))
                single, multi = Uniciclo(program), Multiciclo(program)
                single.run()
                multi.run()
                self.assertIsNone(multi.fault)
                self.assertEqual(multi.exit_code, single.exit_code)
                self.assertEqual(multi.instructions, single.instructions)
                self.assertEqual(multi.regs.dump(), single.regs.dump())
                self.assertEqual(multi.fregs.dump(), single.fregs.dump())
                self.assertEqual(multi.memory.dump(), single.memory.dump())
                self.assertGreater(multi.cycle, single.cycle)

    def test_invalid_access_stops_with_fault(self):
        cpu = Multiciclo(assemble("lw a0, -4(zero)"))
        cpu.run()
        self.assertTrue(cpu.halted)
        self.assertIsNotNone(cpu.fault)


if __name__ == "__main__":
    unittest.main()
