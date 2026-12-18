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
        self.assertEqual([(t["d"], t["ort"]) for t in gelaufen], [("2026-11-18", "Dresden"), ("2026-12-13", "Dortmund")])
        self.assertEqual(gelaufen[1]["rennen"], ["1370770", "1370771"])
        self.assertEqual(gelaufen[1]["nr"], {"1370770": 1, "1370771": 2})

    def test_renntag(self):
        # echte Seite: alle Rennen in EINEM Block -> Nr/Zeit müssen je Link gelesen werden
        r = self.m.lies_renntag(self.lies("renntag.html"))
        self.assertEqual([(x["nr"], x["z"], x["s"]) for x in r], [(1, "10:35", "S"), (2, "11:08", "S")])
        self.assertEqual((r[1]["kat"], r[1]["dist"], r[1]["preis"]), ("Ausgleich III", 1700, 7000))
        self.assertNotIn("kat", r[0])
        self.assertTrue(r[1]["name"].endswith("V4/1"))  # voller Name aus title, nicht der gekürzte

    def test_starter(self):
        r = self.m.lies_rennen(self.lies("starter.html"))
        # Bahn aus dem Rennkopf, nicht aus der ersten <h1> (Cookie-Fenster)
        self.assertEqual((r["bahn"], r["d"], r["z"]), ("Dortmund", "2026-12-20", "11:08"))
        # Preis aus den Rennfakten, nicht die "10.000 € Poolgarantie" im Namen
        self.assertEqual((r["kat"], r["dist"], r["preis"], r["boden"], r["erg"]), ("Ausgleich III", 1700, 7000, "Sand", 0))
        self.assertEqual(r["status"], "Endgültiges Starterfeld")
        p = r["p"]
        self.assertEqual(len(p), 3)
        self.assertEqual((p[0]["n"], p[0]["ausr"], p[0]["gag"], p[0]["kg"], p[0]["box"]), ("Sternenglanz", "Sb.", 72, 60, 4))
        self.assertEqual((p[1]["n"], p[1]["j"], p[1]["t"], p[1]["erl"], p[1]["q"]), ("Grauer Blitz (IRE)", "B. Jung", "P. Trainer", 2, 4.5))
        self.assertNotIn("gag", p[2])
        self.assertNotIn("q", p[0])

    def test_ergebnis(self):
        r = self.m.lies_rennen(self.lies("ergebnis.html"))
        self.assertEqual((r["bahn"], r["status"], r["zeit_s"], r["erg"], r["boden"]), ("Dortmund", "Ergebnis", 77.14, 1, "Sand (nass)"))
        self.assertEqual([(x.get("pl"), x["nr"], x.get("ab")) for x in r["p"]],
                         [(1, 6, None), (2, 2, 3.75), (3, 7, 0.5), (4, 3, 0.2), (None, 5, None)])
        self.assertEqual((r["p"][3]["n"], r["p"][3]["ausr"]), ("Wolkenläufer (FR)", "O."))
        self.assertEqual((r["p"][0]["q"], r["p"][0]["erl"]), (8.4, 2))
        self.assertEqual(r["p"][4]["st"], "-")

    def test_laengen(self):
        self.assertEqual(self.m.laengen("Kopf"), 0.2)
        self.assertEqual(self.m.laengen("1 1/4 Längen"), 1.25)
        self.assertIsNone(self.m.laengen("leicht"))


if __name__ == "__main__":
    unittest.main()
