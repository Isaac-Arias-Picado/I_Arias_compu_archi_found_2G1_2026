import unittest
from pathlib import Path

from cpu.multiciclo import Multiciclo
from cpu.pipeline import Pipeline
from cpu.uniciclo import Uniciclo
from isa.assembler import assemble

PROGRAMS = Path(__file__).parent / "programs"

ALL_PROGRAMS = sorted(path.name for path in PROGRAMS.glob("*.s"))


def run_both(source, forwarding=False):
    program = assemble(source)
    single, pipe = Uniciclo(program), Pipeline(program, forwarding=forwarding)
    single.run()
    pipe.run()
    return single, pipe


class PipelineTests(unittest.TestCase):
    def test_forward_event_identifies_the_latest_producer(self):
        program = assemble("addi a0, zero, 1\naddi a0, zero, 2\nadd a1, a0, a0\nret")
        pipe = Pipeline(program, forwarding=True)
        for _ in range(5):
            pipe.step()
        events = [e for e in pipe.hazards if e.get("resolution") == "forward"]
        self.assertEqual(len(events), 1)
        self.assertIn("x10 desde MEM en EX", events[0]["label"])
        self.assertIn("forward", pipe.active_modules)
        pipe.run()
        self.assertEqual(pipe.regs.read(11), 4)

    def test_snapshots_survive_speculative_fetch_and_match_cycle_events(self):
        pipe = Pipeline(assemble("addi a0, zero, 3\nadd a1, a0, a0\nret"))
        self.assertFalse(any(pipe.snapshot()["stages"].values()))
        events = []
        while not pipe.halted and pipe.cycle < 32:
            pipe.step()
            frame = pipe.snapshot()
            for event in frame["hazards"]:
                events.append(event["kind"])
                self.assertIn("hazard", frame["active_modules"])
                if event["kind"] == "data":
                    self.assertIn("x10", event["label"])
                    self.assertTrue(frame["stages"]["ID"].startswith("add "))
                else:
                    self.assertIsNotNone(frame["stages"]["EX"])
        self.assertEqual(events, ["data", "data", "control"])
        self.assertIsNone(pipe.fault)
        self.assertEqual(pipe.regs.read(11), 6)
        self.assertEqual(pipe.exit_code, 3)
        pipe.reset()
        self.assertEqual(pipe.hazards, [])
        self.assertFalse(any(pipe.snapshot()["stages"].values()))

    def test_snapshot_does_not_hide_an_invalid_executed_instruction(self):
        pipe = Pipeline(assemble("addi a0, zero, 1\nret"))
        pipe.memory.write(0, 4, 0)
        pipe.step()
        self.assertEqual(pipe.snapshot()["stages"]["IF"], "0x00000000")
        pipe.step()
        self.assertTrue(pipe.halted)
        self.assertIsNotNone(pipe.snapshot()["fault"])

    def test_same_result_as_uniciclo(self):
        for forwarding in (False, True):
            for name in ALL_PROGRAMS:
                with self.subTest(name, forwarding=forwarding):
                    single, pipe = run_both((PROGRAMS / name).read_text(encoding="utf-8"), forwarding)
                    self.assertIsNone(pipe.fault)
                    self.assertEqual(pipe.exit_code, single.exit_code)
                    self.assertEqual(pipe.instructions, single.instructions)
                    self.assertEqual(pipe.regs.dump(), single.regs.dump())
                    self.assertEqual(pipe.fregs.dump(), single.fregs.dump())
                    self.assertEqual(pipe.memory.dump(), single.memory.dump())

    def test_forwarding_never_takes_more_cycles_than_stalls(self):
        for name in ALL_PROGRAMS:
            with self.subTest(name):
                source = (PROGRAMS / name).read_text(encoding="utf-8")
                _, stalls = run_both(source)
                _, forwarded = run_both(source, forwarding=True)
                self.assertLessEqual(forwarded.cycle, stalls.cycle)

    def test_forwarding_removes_the_stalls_of_alu_dependencies(self):
        # distancia 1 (desde MEM) y distancia 2 (desde WB), sin ningun ciclo perdido
        source = "main:\n addi a0, zero, 1\n add a1, a0, a0\n sub a2, a1, a0\n ret\n"
        single, pipe = run_both(source, forwarding=True)
        self.assertEqual(pipe.regs.dump(), single.regs.dump())
        self.assertEqual(pipe.cycle, pipe.instructions + 4)

    def test_forwarding_load_use_stalls_one_cycle(self):
        # el dato del lw existe hasta MEM, asi que la que lo usa justo detras espera un ciclo
        # el sw tambien recibe su dato adelantado (a0 recien calculado)
        source = ("main:\n addi a0, zero, 5\n sw a0, 64(zero)\n lw a1, 64(zero)\n"
                  " add a2, a1, a1\n ret\n")
        single, pipe = run_both(source, forwarding=True)
        self.assertEqual(pipe.regs.dump(), single.regs.dump())
        self.assertEqual(pipe.regs.read(12), 10)
        self.assertEqual(pipe.cycle, pipe.instructions + 4 + 1)

    def test_ideal_cycles_are_instructions_plus_four(self):
        # sin riesgos ni saltos: la primera instruccion tarda 5 ciclos y luego sale una por ciclo
        _, pipe = run_both((PROGRAMS / "pipeline_indep.s").read_text(encoding="utf-8"))
        self.assertEqual(pipe.cycle, pipe.instructions + 4)

    def test_raw_hazard_stalls_two_cycles(self):
        # dependencia con la instruccion de adelante: espera a que escriba en WB
        source = "main:\n addi a0, zero, 1\n add a1, a0, a0\n ret\n"
        single, pipe = run_both(source)
        self.assertEqual(pipe.regs.dump(), single.regs.dump())
        self.assertEqual(pipe.cycle, pipe.instructions + 4 + 2)

    def test_raw_hazard_at_distance_two_stalls_one_cycle(self):
        source = "main:\n addi a0, zero, 1\n nop\n add a1, a0, a0\n ret\n"
        single, pipe = run_both(source)
        self.assertEqual(pipe.regs.dump(), single.regs.dump())
        self.assertEqual(pipe.cycle, pipe.instructions + 4 + 1)

    def test_five_stages_are_filled(self):
        pipe = Pipeline(assemble("addi a0, zero, 1\naddi a1, zero, 2\naddi a2, zero, 3\n"
                                 "addi a3, zero, 4\naddi a4, zero, 5\nret"))
        for _ in range(5):
            pipe.step()
        self.assertTrue(all(pipe.stages().values()))

    def test_taken_branch_flushes_two_instructions(self):
        source = (
            "main:\n"
            " addi a0, zero, 1\n"
            " addi a1, zero, 1\n"
            " nop\n"
            " nop\n"
            " beq a0, a1, salto\n"
            " addi a2, zero, 77\n"   # se busca en ID cuando beq esta en EX: debe descartarse
            " addi a3, zero, 88\n"   # se busca en IF: debe descartarse
            "salto:\n"
            " addi a4, zero, 5\n"
            " ret\n"
        )
        single, pipe = run_both(source)
        self.assertEqual(pipe.regs.read(12), 0)
        self.assertEqual(pipe.regs.read(13), 0)
        self.assertEqual(pipe.regs.read(14), 5)
        self.assertEqual(pipe.regs.dump(), single.regs.dump())
        self.assertEqual(pipe.instructions, single.instructions)
        # 2 ciclos perdidos por el salto tomado
        self.assertEqual(pipe.cycle, pipe.instructions + 4 + 2)

    def test_not_taken_branch_loses_no_cycles(self):
        source = (
            "main:\n"
            " addi a0, zero, 1\n"
            " addi a1, zero, 2\n"
            " nop\n"
            " nop\n"
            " beq a0, a1, salto\n"
            " addi a2, zero, 7\n"
            "salto:\n"
            " ret\n"
        )
        single, pipe = run_both(source)
        self.assertEqual(pipe.regs.dump(), single.regs.dump())
        self.assertEqual(pipe.regs.read(12), 7)
        self.assertEqual(pipe.cycle, pipe.instructions + 4)

    def test_ecall_exit_discards_younger_instructions(self):
        source = "main:\n li a0, 7\n li a7, 93\n nop\n nop\n ecall\n li a0, 1\n"
        single, pipe = run_both(source)
        self.assertIsNone(pipe.fault)
        self.assertEqual(pipe.exit_code, 7)
        self.assertEqual(pipe.exit_code, single.exit_code)
        self.assertEqual(pipe.regs.read(10), 7)
        self.assertEqual(pipe.instructions, single.instructions)

    def test_invalid_access_stops_with_fault(self):
        pipe = Pipeline(assemble("lw a0, -4(zero)"))
        pipe.run()
        self.assertTrue(pipe.halted)
        self.assertIsNotNone(pipe.fault)


class CycleTimeTests(unittest.TestCase):
    def test_time_is_cycles_times_cycle_time(self):
        for forwarding in (False, True):
            with self.subTest(forwarding=forwarding):
                cpu = Pipeline(assemble((PROGRAMS / "pipeline_loaduse.s").read_text()), forwarding=forwarding)
                cpu.run()
                self.assertEqual(cpu.time_ns, cpu.cycle * cpu.cycle_time_ns)

    def test_cycle_times_follow_the_hardware_model(self):
        program = assemble("addi a0, zero, 1")
        uniciclo, multiciclo = Uniciclo(program), Multiciclo(program)
        stalls = Pipeline(program, forwarding=False)
        forwarding = Pipeline(program, forwarding=True)
        # el adelantamiento alarga el ciclo, el uniciclo es el mas lento
        self.assertGreater(forwarding.cycle_time_ns, stalls.cycle_time_ns)
        self.assertGreater(uniciclo.cycle_time_ns, forwarding.cycle_time_ns)
        self.assertGreaterEqual(stalls.cycle_time_ns, multiciclo.cycle_time_ns)

    def test_forwarding_still_wins_in_time_on_dependent_code(self):
        source = (PROGRAMS / "pipeline_loop.s").read_text()
        times = {}
        for forwarding in (False, True):
            cpu = Pipeline(assemble(source), forwarding=forwarding)
            cpu.run()
            times[forwarding] = cpu.time_ns
        self.assertLess(times[True], times[False])


if __name__ == "__main__":
    unittest.main()
