"""Run with: python -m unittest discover tests"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import gui


class GuiChecks(unittest.TestCase):
    def test_hill_climbing_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            gui.DB = Path(tmp) / "test.db"
            gui.init()
            s = gui.state()
            self.assertEqual(len(s["datasets"]), 2)  # small and medium load
            small = next(d for d in s["datasets"] if d["name"] == "small_faculty.json")
            gui.execute(dict(algorithm="HC", dataset=small["id"], repeats=1,
                             parameters=dict(time_limit=1, seed=1)))
            run = gui.state()["runs"][0]
            self.assertEqual(len(run["rows"]), small["counts"]["classes"])
            self.assertGreaterEqual(run["penalty"], 0)
            self.assertTrue(run["history"])
            with self.assertRaises(ValueError):
                gui.execute(dict(algorithm="GA", dataset=small["id"], parameters={}))

    def test_bad_dataset(self):
        with self.assertRaises(ValueError):
            gui.check('{"classes": []}')
