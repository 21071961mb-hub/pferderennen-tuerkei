"""Ende-zu-Ende-Test mit erfundenen Testdaten (tests/fixtures).

Kopiert das Repo in einen temporären Ordner, damit daten/ unberührt bleibt.
Start: python -m unittest discover -s tests
"""
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def run(cwd: Path, *args: str) -> str:
    r = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"{args} schlug fehl:\n{r.stdout}\n{r.stderr}")
    return r.stdout


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for teil in ("schema", "scripts", "stammdaten", "tests"):
            shutil.copytree(REPO / teil, self.tmp / teil)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_import_pruefung_auswertung(self):
        fx = self.tmp / "tests" / "fixtures"
        out = run(self.tmp, "scripts/import_betfair.py", "--datei", str(fx / "betfair_uk_win.csv"),
                  "--land", "GB", "--markt", "sieg")
        self.assertIn("5 Quoten gelesen, 5 neu", out)
        self.assertIn("Neuebahn", out)  # unbekannte Bahn wird gemeldet

        # zweiter Lauf darf nichts doppeln
        out = run(self.tmp, "scripts/import_betfair.py", "--datei", str(fx / "betfair_uk_win.csv"),
                  "--land", "GB", "--markt", "sieg")
        self.assertIn("0 neu", out)

        run(self.tmp, "scripts/import_rpscrape.py", str(fx / "rpscrape_gb.csv"))
        self.assertIn("Prüfung: OK", run(self.tmp, "scripts/pruefen.py"))

        rennen = list(csv.DictReader((self.tmp / "daten/GB/2026/rennen.csv").read_text(encoding="utf-8").splitlines()))
        self.assertEqual(rennen[0]["rennen_id"], "GB-kempton-20261211-1305")
        quoten = list(csv.DictReader((self.tmp / "daten/GB/2026/quoten.csv").read_text(encoding="utf-8").splitlines()))
        self.assertIn("GB-kempton-20261211-1305", {q["rennen_id"] for q in quoten})  # Quellen passen zusammen

        erg = {e["pferd"]: e for e in csv.DictReader((self.tmp / "daten/GB/2026/ergebnisse.csv").read_text(encoding="utf-8").splitlines())}
        self.assertEqual(erg["testpferd-eins"]["platz"], "1")  # '(IRE)' entfernt, passt zu Betfair
        self.assertEqual(erg["testpferd-drei"]["status"], "nicht_beendet")

        run(self.tmp, "scripts/auswertung.py")
        fav = (self.tmp / "auswertung/favoriten.md").read_text(encoding="utf-8")
        # Rennen 1: Favorit 2.5 gewinnt (+1.5), Rennen 2: Favorit 1.8 verliert (-1) => +0.50
        self.assertIn("| GB | 2 | 1 | 50.0 % | +0.50 EUR | 25.0 % |", fav)
        jockeys = (self.tmp / "auswertung/jockeys.md").read_text(encoding="utf-8")
        self.assertIn("| Name |", jockeys)

    def test_pruefung_findet_fehler(self):
        pfad = self.tmp / "daten/GB/2026/quoten.csv"
        pfad.parent.mkdir(parents=True)
        pfad.write_text("rennen_id,datum,land,rennbahn,startzeit,pferd,pferd_name,quelle,markt,art,wert,"
                        "wap_vorher,wap_morgen,volumen,gewonnen\n"
                        "GB-x-20261211-1305,,,,,p,,betfair,gewinn,BSP,abc,,,,\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "scripts/pruefen.py"], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("'markt' = 'gewinn'", r.stdout)
        self.assertIn("'wert' = 'abc' ist keine Zahl", r.stdout)


if __name__ == "__main__":
    unittest.main()
