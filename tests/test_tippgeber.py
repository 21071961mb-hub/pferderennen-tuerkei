"""Startet tests/tippgeber_test.js, damit die Prüfung bei GitHub ihn mit ausführt."""
import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class Tippgeber(unittest.TestCase):
    def test_node(self):
        r = subprocess.run(["node", str(Path(__file__).with_name("tippgeber_test.js"))], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
