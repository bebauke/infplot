import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from infplot import doctor  # noqa: E402


class TestDoctor(unittest.TestCase):
    def test_git_link_detection(self):
        self.assertTrue(doctor._is_git_link(r"C:\Users\x\AppData\Local\Programs\Git\usr\bin\link.exe"))
        self.assertFalse(doctor._is_git_link(r"C:\Program Files\Microsoft Visual Studio\link.exe"))

    def test_collect_checks_reports_missing_tools(self):
        with patch("infplot.doctor._which", return_value=None):
            checks = doctor.collect_checks()

        self.assertTrue(len(checks) >= 4)
        self.assertTrue(any(not c.ok for c in checks))

    def test_collect_checks_flags_git_link(self):
        values = {
            "cl": r"C:\VS\cl.exe",
            "rc": r"C:\SDK\rc.exe",
            "link": r"C:\Users\x\AppData\Local\Programs\Git\usr\bin\link.exe",
            "cargo": r"C:\Users\x\.cargo\bin\cargo.exe",
        }

        def fake_which(name: str):
            return values.get(name)

        with patch("infplot.doctor._which", side_effect=fake_which):
            checks = doctor.collect_checks()

        link_checks = [c for c in checks if c.name == "MSVC linker selection"]
        self.assertEqual(1, len(link_checks))
        self.assertFalse(link_checks[0].ok)


if __name__ == "__main__":
    unittest.main()
