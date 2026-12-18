"""Tests für den Abruf Deutschland (mit selbst gebauten Beispielseiten, ohne Internet)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
FIX = ROOT / "tests" / "fixtures" / "de"

try:
    import bs4  # noqa: F401
    HAT_BS4 = True
except ImportError:
    HAT_BS4 = False


@unittest.skipUnless(HAT_BS4, "beautifulsoup4 fehlt")
class DeAktuell(unittest.TestCase):
    def setUp(self):
        import de_aktuell
        self.m = de_aktuell

    def lies(self, name):
        return (FIX / name).read_text(encoding="utf-8")

    def test_uebersicht(self):
        tage = self.m.lies_uebersicht(self.lies("uebersicht.html"))
        kommend = [t for t in tage if t["id"]]
        self.assertEqual([t["ort"] for t in kommend], ["Dortmund", "Mülheim"])
        gelaufen = [t for t in tage if not t["id"]]
        self.assertEqual(gelaufen[0]["rennen"], ["1370770", "1370771"])

    def test_renntag(self):
        r = self.m.lies_renntag(self.lies("renntag.html"))
        self.assertEqual([(x["nr"], x["z"], x["s"]) for x in r], [(1, "10:35", "S"), (2, "11:08", "S")])

    def test_starter(self):
        r = self.m.lies_rennen(self.lies("starter.html"))
        self.assertEqual((r["kat"], r["dist"], r["preis"], r["boden"], r["erg"]), ("Ausgleich III", 1700, 7000, "Sand", 0))
        p = r["p"]
        self.assertEqual(len(p), 3)
        self.assertEqual((p[0]["n"], p[0]["ausr"], p[0]["gag"], p[0]["kg"]), ("Sternenglanz", "Sb.", 72, 60))
        self.assertEqual((p[1]["j"], p[1]["erl"], p[1]["q"]), ("B. Jung", 2, 4.5))

    def test_ergebnis(self):
        r = self.m.lies_rennen(self.lies("ergebnis.html"))
        self.assertEqual((r["status"], r["zeit_s"], r["erg"]), ("Ergebnis", 77.14, 1))
        self.assertEqual([(x["pl"], x["nr"], x.get("ab")) for x in r["p"]], [(1, 6, None), (2, 2, 3.75), (3, 7, 0.5)])

    def test_laengen(self):
        self.assertEqual(self.m.laengen("Kopf"), 0.2)
        self.assertEqual(self.m.laengen("1 1/4 Längen"), 1.25)
        self.assertIsNone(self.m.laengen("leicht"))


if __name__ == "__main__":
    unittest.main()
