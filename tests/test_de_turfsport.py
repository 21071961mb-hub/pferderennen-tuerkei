"""Tests für das ältere Deutschland-Archiv von turfsport.de (gespeicherte Seiten, ohne Internet).
Abgleich am 19.12.2026: dasselbe Rennen (Dortmund 28.12.2025, R5) bei deutscher-galopp.de -> 88 Felder, 0 Abweichungen."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
FIX = ROOT / "tests" / "fixtures" / "ts"

try:
    import requests  # noqa: F401  (de_aktuell braucht es beim Import nicht, aber sicherheitshalber)
except ImportError:
    pass
import de_turfsport as t  # noqa: E402


class Turfsport(unittest.TestCase):
    def setUp(self):
        self.h = (FIX / "rennen.html").read_text(encoding="utf-8")

    def test_kalender(self):
        self.assertEqual(t.renntage_am((FIX / "kalender.html").read_text(encoding="utf-8"), "2026-04-25"), ["duesseldorf"])

    def test_rennnummern(self):
        self.assertEqual(t.rennnummern(self.h, "dortmund", "2025-12-28"), list(range(1, 9)))

    def test_rennen(self):
        r = t.lies_rennen(self.h, "dortmund", "2025-12-28", 5, "u")
        self.assertEqual((r["id"], r["b"], r["bahn"], r["z"], r["dist"], r["preis"], r["kat"]),
                         ("TS-dortmund-20251228-5", "dortmund", "Dortmund", "12:17", 1200, 6000, "Ausgleich IV"))
        self.assertEqual(r["quoten"], {"sieg": 4.5, "platz": [1.5, 1.6, 1.4], "zweier": 25.3, "dreier": 62.7,
                                       "zwilling": [2.6, 2.6, 2.3]})
        self.assertEqual(len(r["p"]), 11)
        s = r["p"][0]
        self.assertEqual((s["pl"], s["n"], s["nr"], s["box"], s["j"], s["kg"], s["t"], s["q"]),
                         (1, "After Time (IRE)", 10, 2, "Sibylle Vogt", 56.0, "Steven Leirs", 4.5))
        self.assertEqual([p["pl"] for p in r["p"]], list(range(1, 12)))

    def test_nur_endgueltig(self):
        vorl = self.h.replace("Endgültiges Ergebnis", "Vorläufiges Ergebnis")
        self.assertIsNone(t.lies_rennen(vorl, "dortmund", "2025-12-28", 5, "u"))
        self.assertIsNone(t.lies_rennen("<html></html>", "dortmund", "2025-12-28", 5, "u"))


if __name__ == "__main__":
    unittest.main()
