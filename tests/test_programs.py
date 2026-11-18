import unittest
from pathlib import Path

from cpu.uniciclo import Uniciclo
from isa.assembler import assemble

PROGRAMS = Path(__file__).parent / "programs"


def run_program(name):
    program = assemble((PROGRAMS / name).read_text(encoding="utf-8"))
    cpu = Uniciclo(program)
    cpu.run()
    return program, cpu


class ClangProgramTests(unittest.TestCase):
    def test_sum_squares_and_matrix(self):
        program, cpu = run_program("clang_sum_squares.s")
        self.assertIsNone(cpu.fault)
        self.assertEqual(program.entry, 0)
        # suma de i*i para i de 0 a 9 (285) mas el elemento [2][2] de la matriz 3x3 (9)
        self.assertEqual(cpu.exit_code, 294)
        self.assertEqual(cpu.regs.read(2), cpu.memory_size)
        self.assertEqual(cpu.cycle, cpu.instructions)

    def test_stack_contents(self):
        _, cpu = run_program("clang_sum_squares.s")
        base = cpu.memory_size - 112
        squares = [cpu.memory.read(base + 60 + 4 * i, 4) for i in range(10)]
        self.assertEqual(squares, [i * i for i in range(10)])
        matrix = [cpu.memory.read(base + 16 + 4 * k, 4) for k in range(9)]
        self.assertEqual(matrix, [(i + 1) * (j + 1) for i in range(3) for j in range(3)])


if __name__ == "__main__":
    unittest.main()
