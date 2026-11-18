import struct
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


class ClangFloatProgramTests(unittest.TestCase):
    def test_float_and_double(self):
        program, cpu = run_program("clang_float_double.s")
        self.assertIsNone(cpu.fault)
        # la constante .LCPI0_0 queda antes de main, igual que en la salida de GodBolt
        self.assertEqual((program.symbols[".LCPI0_0"], program.entry), (0, 8))
        # suma de 1.5*i (15.0) mas suma de 2.5*i (25.0) mas m[1][1] = 25.0*2 (50.0)
        self.assertEqual(cpu.exit_code, 90)

    def test_stack_contents(self):
        _, cpu = run_program("clang_float_double.s")
        base = cpu.memory_size - 144

        def read(addr, fmt, width):
            return struct.unpack(fmt, cpu.memory.read(addr, width).to_bytes(width, "little"))[0]

        self.assertEqual([read(base + 112 + 4 * i, "<f", 4) for i in range(5)], [1.5 * i for i in range(5)])
        self.assertEqual([read(base + 72 + 8 * i, "<d", 8) for i in range(5)], [2.5 * i for i in range(5)])
        self.assertEqual(read(base + 64, "<f", 4), 15.0)
        self.assertEqual(read(base + 56, "<d", 8), 25.0)
        self.assertEqual([read(base + 24 + 8 * k, "<d", 8) for k in range(4)], [0.0, 25.0, 25.0, 50.0])


if __name__ == "__main__":
    unittest.main()
