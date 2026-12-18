"""Türkei: TJK-Programm (CSV) und Ergebnis (PDF) einlesen, prüfen und Seite bauen.
Die Testdateien sind echte TJK-Dateien vom 05.12.2026 (İstanbul)."""
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FX = REPO / "tests" / "fixtures" / "tjk"


def run(cwd, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise AssertionError(f"{args} schlug fehl:\n{r.stdout}\n{r.stderr}")
    return r.stdout


try:
    import pdfplumber  # noqa: F401
    PDF = True
except ImportError:
    PDF = False


FIXTURES = FX.exists() and any(FX.glob("*Programi*.csv"))


@unittest.skipUnless(FIXTURES, "TJK-Testdateien liegen nur auf dem PC (öffentliches Repo)")
class Tuerkei(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for teil in ("schema", "scripts", "stammdaten", "seite"):
            shutil.copytree(REPO / teil, self.tmp / teil)
        self.ein = self.tmp / "eingang" / "tuerkei"
        self.ein.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def lies(self, name):
        with (self.tmp / "daten" / "TR" / "2026" / name).open(encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_programm(self):
        shutil.copy(next(FX.glob("*Programi*.csv")), self.ein)
        out = run(self.tmp, "scripts/import_tjk.py")
        self.assertIn("8 Rennen, 84 Pferde", out)
        self.assertTrue(any((self.ein / "erledigt").iterdir()))
        prog = {z["pferd"]: z for z in self.lies("tjk_programm.csv")}
        self.assertEqual(prog["don-cici"]["agf"], "55.24")
        self.assertEqual(prog["mr-hermes"]["tercihli_start"], "1")
        run(self.tmp, "scripts/pruefen.py")
        # zweiter Lauf mit derselben Datei darf nichts doppeln
        shutil.copy(next(FX.glob("*Programi*.csv")), self.ein)
        run(self.tmp, "scripts/import_tjk.py")
        self.assertEqual(len(self.lies("starter.csv")), 84)

    @unittest.skipUnless(PDF, "pdfplumber fehlt")
    def test_ergebnis_und_seite(self):
        for f in FX.iterdir():
            shutil.copy(f, self.ein)
        run(self.tmp, "scripts/import_tjk.py")
        erg = {(z["rennen_id"], z["platz"]): z for z in self.lies("ergebnisse.csv")}
        sieger = erg[("TR-istanbul-20261205-1900", "1")]
        self.assertEqual(sieger["pferd"], "herkhan-star")
        self.assertEqual(sieger["sp_dezimal"], "6.2")
        self.assertEqual(erg[("TR-istanbul-20261205-2130", "1")]["pferd"], "cevathan")
        run(self.tmp, "scripts/pruefen.py")
        out = run(self.tmp, "scripts/seite_bauen.py")
        self.assertIn("8 Rennen (8 mit Programm, 8 mit Ergebnis)", out)
        html = (self.tmp / "_site" / "index.html").read_text(encoding="utf-8")
        self.assertIn("window.DATEN=", html)
        # online/ ohne Zugangscode muss abbrechen (sonst lägen die Daten offen im Netz)
        r = subprocess.run([sys.executable, "-X", "utf8", "scripts/seite_bauen.py", "online"], cwd=self.tmp,
                           capture_output=True, text=True, encoding="utf-8", env={k: v for k, v in __import__("os").environ.items() if k != "SEITEN_CODE"})
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.tmp / "online" / "index.html").exists())


if __name__ == "__main__":
    unittest.main()
