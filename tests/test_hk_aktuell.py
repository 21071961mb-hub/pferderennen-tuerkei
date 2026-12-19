"""Tests für Hongkong (racing.hkjc.com): echte, gespeicherte Seiten vom 16./19.12.2026, ohne Internet.
Die Seiten (tests/fixtures/hk/) liegen nur auf dem PC (öffentliches Repo, HKJC-Inhalte); ohne sie werden die
Seiten-Tests übersprungen, Hilfs- und Wett-Tests laufen immer."""
import datetime as dt
import gzip
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
FIX = ROOT / "tests" / "fixtures" / "hk"

try:
    import bs4  # noqa: F401
    HAT_BS4 = True
except ImportError:
    HAT_BS4 = False


def seite(name):
    return gzip.decompress((FIX / (name + ".html.gz")).read_bytes()).decode("utf-8")


class HkHilfen(unittest.TestCase):
    def test_abstaende(self):
        import hk_aktuell as hk
        self.assertEqual(hk.lbw("1-1/2"), 1.5)
        self.assertEqual(hk.lbw("3/4"), 0.75)
        self.assertEqual(hk.lbw("SH"), 0.1)
        self.assertEqual(hk.lbw("N"), 0.3)
        self.assertEqual(hk.lbw("---"), 0.0)
        self.assertEqual(hk.lbw("12"), 12.0)
        self.assertIsNone(hk.lbw(""))

    def test_zeit_name_jockey(self):
        import hk_aktuell as hk
        self.assertEqual(hk.zeit_s("2:17.35"), 137.35)
        self.assertEqual(hk.zeit_s("57.12"), 57.12)
        self.assertEqual(hk.name_ohne_code("PERFECT PAIRING (J331)"), "PERFECT PAIRING")
        self.assertEqual(hk.jockey("H Bentley (-2)"), "H Bentley")
        self.assertEqual(hk.kg(135), 61.2)


@unittest.skipUnless(HAT_BS4 and (FIX / "res.html.gz").exists(), "beautifulsoup4 oder HKJC-Testseiten fehlen")
class HkSeiten(unittest.TestCase):
    def test_ergebnis(self):
        import hk_aktuell as hk
        r = hk.lies_ergebnis(seite("res"))
        self.assertEqual(r["erg"], 1)
        self.assertEqual((r["nr"], r["dist"], r["kat"], r["name"], r["preis"]), (1, 2200, "Class 5", "HERON HANDICAP", 875000))
        self.assertEqual(r["boden"], "Gras, Good")
        sieger = [p for p in r["p"] if p.get("pl") == 1][0]
        self.assertEqual((sieger["nr"], sieger["n"], sieger["q"], sieger["box"], sieger["lb"]), (12, "PERFECT PAIRING", 4.9, 10, 115))
        self.assertEqual(r["zeit_s"], 137.35)
        self.assertEqual(r["quoten"]["sieg"], [["12", 4.9]])
        self.assertEqual(r["quoten"]["quinella"], [["1,12", 287.25]])
        self.assertEqual(len(r["quoten"]["platz"]), 3)
        # Gegencheck innerhalb der Seite: Siegquote x HK$10 = WIN-Dividende
        self.assertAlmostEqual(sieger["q"] * 10, [z for z in r["div"] if z[0] == "WIN"][0][2], places=1)
        self.assertEqual(hk.renn_nummern(seite("res"), "localresults"), list(range(1, 10)))

    def test_programm(self):
        import hk_aktuell as hk
        r = hk.lies_programm(seite("rc"))
        self.assertEqual((r["d"], r["z"], r["bahn"], r["nr"], r["dist"], r["preis"]), ("2026-12-20", "12:30", "Sha Tin", 1, 1400, 1170000))
        self.assertEqual(len(r["p"]), 14)  # ohne Ersatzpferde (Stand-by)
        p1 = r["p"][0]
        self.assertEqual((p1["nr"], p1["n"], p1["box"], p1["j"], p1["t"], p1["kg"]), (1, "SECRET HEDGE", 14, "M Chadwick", "J Size", 61.2))
        self.assertEqual(hk.renn_nummern(seite("rc"), "racecard"), list(range(1, 12)))

    def test_termine(self):
        import hk_aktuell as hk
        t = hk.lies_termine(seite("fix"), 2026, 12)
        self.assertIn({"d": "2026-12-20", "c": "ST"}, t)
        self.assertIn({"d": "2026-12-16", "c": "HV"}, t)
        self.assertEqual(len(t), 9)

    def test_sammeln_ohne_internet(self):
        import hk_aktuell as hk
        geladen = []

        def holen(url):
            geladen.append(url)
            if "fixture" in url:
                return seite("fix")
            if "localresults" in url and "2026/12/16" in url and url.endswith("RaceNo=1"):
                return seite("res")
            if "racecard" in url and "2026/12/20" in url and url.endswith("RaceNo=1"):
                return seite("rc")
            return "<html></html>"
        heute = dt.date(2026, 12, 19)
        d = hk.sammeln({"rennen": []}, heute, dt.datetime(2026, 12, 19, 20, 0), holen=holen)
        ids = {r["id"]: r for r in d["rennen"]}
        self.assertIn("HK-20261216-HV-1", ids)
        self.assertEqual(ids["HK-20261216-HV-1"]["erg"], 1)
        self.assertIn("HK-20261220-ST-1", ids)
        self.assertEqual(ids["HK-20261220-ST-1"]["z"], "12:30")
        # alle Rennen des Tages werden über die Links gefunden (R2–R9 bzw. R2–R11 liefern hier leere Seiten)
        self.assertTrue(any("HV&RaceNo=9" in u for u in geladen))
        self.assertTrue(any("ST&RaceNo=11" in u for u in geladen))
        # zweiter Lauf: fertiges Ergebnis wird nicht noch einmal geladen
        geladen.clear()
        hk.sammeln(d, heute, dt.datetime(2026, 12, 19, 20, 0), holen=holen)
        self.assertEqual(sum(1 for u in geladen if "localresults" in u and "2026/12/16" in u and u.endswith("RaceNo=1")), 1)


class HkWetten(unittest.TestCase):
    def rennen(self, quoten=None):
        p = [{"nr": 12, "pl": 1}, {"nr": 1, "pl": 2}, {"nr": 5, "pl": 3}]
        return {"id": "X", "erg": 1, "p": p, "quoten": quoten}

    def test_sieg_und_quinella(self):
        import wetten
        q = {"sieg": [["12", 4.9]], "quinella": [["1,12", 287.25]]}
        w = {"t": "sieg", "tip": [12], "e": 10}
        wetten.hk_auswerten(w, self.rennen(q))
        self.assertEqual((w["st"], w["aus"]), ("gewonnen", 49.0))
        w = {"t": "sieg", "tip": [5], "e": 10}
        wetten.hk_auswerten(w, self.rennen(q))
        self.assertEqual((w["st"], w["aus"]), ("verloren", 0.0))
        w = {"t": "quinella", "tip": [1, 12], "e": 10}
        wetten.hk_auswerten(w, self.rennen(q))
        self.assertEqual((w["st"], w["aus"]), ("gewonnen", 2872.5))
        w = {"t": "quinella", "tip": [5, 12], "e": 10}
        wetten.hk_auswerten(w, self.rennen(q))
        self.assertEqual(w["st"], "verloren")

    def test_totes_rennen_und_ohne_quote(self):
        import wetten
        q = {"sieg": [["12", 3.0], ["1", 6.0]]}
        w = {"t": "sieg", "tip": [1], "e": 10}
        wetten.hk_auswerten(w, self.rennen(q))
        self.assertEqual((w["st"], w["aus"]), ("gewonnen", 60.0))
        w = {"t": "sieg", "tip": [12], "e": 10}
        wetten.hk_auswerten(w, self.rennen(None))
        self.assertEqual((w["st"], w["aus"]), ("treffer_ohne_quote", None))
        w = {"t": "sieg", "tip": [12], "e": 10}
        wetten.hk_auswerten(w, {"id": "X", "erg": 0, "p": []})
        self.assertEqual(w["st"], "offen")


if __name__ == "__main__":
    unittest.main()
