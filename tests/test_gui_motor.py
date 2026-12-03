import unittest
from pathlib import Path
from unittest.mock import patch

from interfaz import motor


class GuiMotorTests(unittest.TestCase):
    def setUp(self):
        self.enter_sessions = patch.object(motor, "sessions", {})
        self.enter_sessions.start()
        self.addCleanup(self.enter_sessions.stop)
        self.source = (Path(__file__).parent / "programs/pipeline_raw.s").read_text(encoding="utf8")

    def assemble(self, model):
        return motor.handle(dict(action="assemble", model=model, source=self.source))["session"]

    def test_step_run_and_reset_for_gui_models(self):
        for model in ("single", "multi", "stall", "forward"):
            with self.subTest(model=model):
                session = self.assemble(model)
                def frame(action):
                    return motor.handle(dict(action=action, session=session))["frame"]
                self.assertEqual(frame("step")["cycle"], 1)
                final = frame("run")
                self.assertIsNone(final["fault"])
                self.assertEqual(final["exit_code"], 3)
                self.assertEqual(frame("reset")["cycle"], 0)

    def test_pair_runs_independent_pipelines(self):
        keys = [self.assemble(model) for model in ("stall", "forward")]
        results = motor.handle(dict(action="run_pair", sessions=keys))["results"]
        self.assertEqual([r["frame"]["exit_code"] for r in results], [3, 3])
        self.assertEqual([r["frame"]["cycle"] for r in results], [10, 8])
