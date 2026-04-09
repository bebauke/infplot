import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import infplot  # noqa: E402


class TestProjectWorkflow(unittest.TestCase):
    def setUp(self):
        self.tmp = ROOT / ".test_tmp"
        if self.tmp.exists():
            for p in sorted(self.tmp.rglob("*"), reverse=True):
                if p.is_file():
                    p.unlink()
                else:
                    p.rmdir()
            self.tmp.rmdir()
        self.tmp.mkdir(parents=True)

    def tearDown(self):
        if self.tmp.exists():
            for p in sorted(self.tmp.rglob("*"), reverse=True):
                if p.is_file():
                    p.unlink()
                else:
                    p.rmdir()
            self.tmp.rmdir()

    def test_init_project_creates_expected_files(self):
        project_root = self.tmp / "demo"
        p = infplot.init_project(project_root, name="Demo")

        self.assertTrue((project_root / "infplot.project.json").exists())
        self.assertTrue((project_root / ".infplot" / "structures").exists())
        self.assertTrue((project_root / ".infplot" / "plotdata").exists())
        self.assertIsNone(p.metadata["head"])

    def test_commit_and_history_chain(self):
        project_root = self.tmp / "chain"
        p = infplot.init_project(project_root)

        c1 = p.commit_structure({"figure": {"title": "A"}}, message="init")
        c2 = p.commit_structure({"figure": {"title": "B"}}, message="next")

        history = p.list_structures()
        self.assertEqual(2, len(history))
        self.assertEqual(c1, history[0]["id"])
        self.assertEqual("init", history[0]["message"])
        self.assertEqual(c2, history[1]["id"])
        self.assertEqual(c1, history[1]["parent"])

    def test_get_structure_head_and_explicit_revision(self):
        project_root = self.tmp / "revs"
        p = infplot.init_project(project_root)

        s1 = {"figure": {"title": "One"}}
        s2 = {"figure": {"title": "Two"}}
        c1 = p.commit_structure(s1, message="one")
        p.commit_structure(s2, message="two")

        self.assertEqual("Two", p.get_structure()["figure"]["title"])
        self.assertEqual("One", p.get_structure(c1)["figure"]["title"])

    def test_plotdata_write_read_delete_clear(self):
        project_root = self.tmp / "data"
        p = infplot.init_project(project_root)

        p.write_plotdata("run/a", {"x": [0, 1], "y": [1, 2]})
        p.write_plotdata("run_b", {"x": [1], "y": [2]})

        self.assertEqual([1, 2], p.read_plotdata("run_a")["y"])

        p.delete_plotdata("run_a")
        with self.assertRaises(FileNotFoundError):
            p.read_plotdata("run_a")

        removed = p.clear_plotdata()
        self.assertEqual(1, removed)

    def test_clear_plotdata_keeps_structure_history(self):
        project_root = self.tmp / "separation"
        p = infplot.init_project(project_root)

        c = p.commit_structure(infplot.default_line_structure(), message="shape")
        p.write_plotdata("batch", {"x": [0, 1], "y": [0, 1]})
        p.clear_plotdata()

        self.assertEqual(c, p.metadata["head"])
        self.assertEqual(1, len(p.list_structures()))
        self.assertEqual("Line Plot", p.get_structure()["figure"]["title"])

    def test_default_line_structure_contains_axis_labels(self):
        s = infplot.default_line_structure(title="T", x_label="$t$", y_label="$y^2$")
        self.assertEqual("T", s["figure"]["title"])
        self.assertEqual("$t$", s["figure"]["axes"]["x"]["label"])
        self.assertEqual("$y^2$", s["figure"]["axes"]["y"]["label"])

    def test_render_line_uses_stubbed_core(self):
        project_root = self.tmp / "render"
        p = infplot.init_project(project_root)
        p.commit_structure(
            infplot.default_line_structure(title="Sig", x_label="$x$", y_label="$\\alpha^2$"),
            message="render",
        )
        p.write_plotdata("d", {"x": [0.0, 1.0], "y": [0.0, 2.0]})

        calls = []

        def fake_show_line(x, y, title=None, x_label=None, y_label=None):
            calls.append(
                {
                    "x": x,
                    "y": y,
                    "title": title,
                    "x_label": x_label,
                    "y_label": y_label,
                }
            )

        original = sys.modules.get("infplot._core")
        sys.modules["infplot._core"] = types.SimpleNamespace(show_line=fake_show_line)
        try:
            p.render_line(data_name="d")
        finally:
            if original is None:
                del sys.modules["infplot._core"]
            else:
                sys.modules["infplot._core"] = original

        self.assertEqual(1, len(calls))
        self.assertEqual("Sig", calls[0]["title"])
        self.assertEqual("$x$", calls[0]["x_label"])
        self.assertEqual("$\\alpha^2$", calls[0]["y_label"])

    def test_open_missing_project_raises(self):
        with self.assertRaises(FileNotFoundError):
            infplot.PlotProject.open(self.tmp / "missing")

    def test_get_structure_without_commit_raises(self):
        p = infplot.init_project(self.tmp / "nohead")
        with self.assertRaises(ValueError):
            p.get_structure("HEAD")

    def test_history_file_is_jsonl(self):
        p = infplot.init_project(self.tmp / "jsonl")
        p.commit_structure({"figure": {"title": "A"}}, message="first")

        history_lines = (self.tmp / "jsonl" / ".infplot" / "history.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(1, len(history_lines))
        parsed = json.loads(history_lines[0])
        self.assertIn("id", parsed)
        self.assertEqual("first", parsed["message"])


if __name__ == "__main__":
    unittest.main()
