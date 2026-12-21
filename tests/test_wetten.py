"""Tests für virtuelle Wetten und das Python-Modell (nur erfundene Daten)."""
import datetime as dt
import json
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import wetten as W  # noqa: E402
from modell import Modell, p_paar_sirasiz  # noqa: E402
import de_aktuell  # noqa: E402


def rennen(rid, d, b, nr, z, pferde, erg=False, bs=None, dist=1400):
    r = {"id": rid, "d": d, "b": b, "nr": nr, "z": z, "dist": dist, "boden": "Kum", "kat": "ŞARTLI 3/DHÖW, 3 Yaşlı İngilizler",
         "erg": 1 if erg else 0, "p": pferde}
    if bs:
        r["bs"] = bs
    return r


def feld(n, sieger=None, zweiter=None, ns=()):
    out = []
    for i in range(1, n + 1):
        p = {"n": f"AT {i}", "id": f"at-{i}", "nr": i, "box": i, "kg": 56 + (i % 3), "j": f"JOKEY {i}", "t": f"ANTRENÖR {i % 4}"}
        if i in ns:
            p["st"] = "nichtstarter"
        elif sieger:
            p["pl"] = 1 if i == sieger else 2 if i == zweiter else 3 + i
        out.append(p)
    return out


class KuponTest(unittest.TestCase):
    def test_budget_und_banko(self):
        beine = [[(1, 0.9), (2, 0.05), (3, 0.05)]] + [[(k, 1 / 8) for k in range(1, 9)] for _ in range(5)]
        k = W.altili_kupon(beine, 1.25, 1000)
        self.assertLess(k["e"], 1000)
        self.assertGreaterEqual(k["e"], 20)
        self.assertEqual(k["sel"][0], [1], "klarer Favorit bleibt Banko")
        self.assertEqual(k["kolon"], 1 * len(k["sel"][1]) * len(k["sel"][2]) * len(k["sel"][3]) * len(k["sel"][4]) * len(k["sel"][5]))
        k5 = W.altili_kupon(beine, 1.25, 5000)
        self.assertLess(k5["e"], 5000)
        self.assertGreater(k5["ph"], k["ph"])

    def test_genau_besser_als_gierig(self):
        # Genaue Aufteilung: höchste Trefferchance unter dem Budget (Vergleich mit allen Aufteilungen)
        import itertools, math
        random.seed(3)
        for _ in range(5):
            beine = []
            for _ in range(6):
                q = sorted((random.random() ** 2 for _ in range(random.randint(5, 9))), reverse=True)
                beine.append([(i + 1, x / sum(q)) for i, x in enumerate(q)])
            k = W.altili_kupon(beine, 1.25, 1000)
            kum = [[sum(x[1] for x in b[:n]) for n in range(len(b) + 1)] for b in beine]
            besser = max(math.prod(kum[i][n] for i, n in enumerate(t)) for t in itertools.product(*[range(1, len(b) + 1) for b in beine])
                         if 1.25 * math.prod(t) < 1000)
            self.assertAlmostEqual(k["ph"], round(besser, 6), places=6)

    def test_birim_1tl(self):
        self.assertEqual(W.birim("sanliurfa"), 1.0)
        self.assertEqual(W.birim("istanbul"), 1.25)

    def test_altili_beine(self):
        tag7 = [rennen(f"r{i}", "2026-12-20", "izmir", i, f"1{i}:00", feld(8)) for i in range(1, 8)]
        self.assertEqual([r["nr"] for r in W.altili_beine(tag7)], [2, 3, 4, 5, 6, 7])
        tag9 = [rennen(f"r{i}", "2026-12-20", "izmir", i, f"1{i}:00", feld(8)) for i in range(1, 10)]
        self.assertEqual([r["nr"] for r in W.altili_beine(tag9)], [1, 2, 3, 4, 5, 6])
        self.assertIsNone(W.altili_beine(tag9[:5]))


class AuswertungTest(unittest.TestCase):
    def test_ikili(self):
        r = rennen("x", "2026-12-20", "izmir", 1, "14:00", feld(8, 5, 3), erg=True,
                   bs=[["GANYAN", "5", 3.1], ["İKİLİ", "3/5", 7.45], ["SIRALI İKİLİ", "5/3", 15.0], ["PLASE İKİLİ", "3/5", 2.0]])
        w = {"t": "ikili", "tip": [3, 5], "e": 100}
        W.ikili_auswerten(w, r)
        self.assertEqual((w["st"], w["aus"]), ("gewonnen", 745.0))
        w = {"t": "ikili", "tip": [3, 4], "e": 100}
        W.ikili_auswerten(w, r)
        self.assertEqual((w["st"], w["aus"]), ("verloren", 0.0))
        r2 = dict(r, bs=[["GANYAN", "5", 3.1]])
        w = {"t": "ikili", "tip": [3, 5], "e": 100}
        W.ikili_auswerten(w, r2)
        self.assertEqual(w["st"], "ungueltig")  # İkili nicht angeboten -> zählt nicht
        w = {"t": "ikili", "tip": [3, 5], "e": 100}
        W.ikili_auswerten(w, dict(r, erg=0))
        self.assertEqual(w["st"], "offen")

    def test_altili_kolon_nichtstarter_eküri(self):
        legs, idx = [], {}
        sieger = [1, 2, 3, 4, 5, 6]
        for i in range(6):
            r = rennen(f"L{i}", "2026-12-20", "adana", i + 1, f"1{i}:00", feld(10, sieger[i], 9), erg=True)
            legs.append(r["id"]); idx[r["id"]] = r
        # Ayak 6: 6 gewinnt, 7 ist Eküri (zählt mit), Ayak 2: Nichtstarter 10 durch Favorit ersetzt
        idx["L5"]["bs"] = [["1. 6'LI GANYAN", "1/2,10/3/4/5/6,7", 1000.0, 50000, 50], ["2. 6'LI GANYAN", "9/9/9/9/9/9", 1.0]]
        w = {"t": "altili", "legs": legs, "sel": [[1], [2, 3], [3], [4], [5], [6, 7, 8]], "misli": 1}
        W.altili_auswerten(w, idx)
        self.assertEqual(w["beine"], 6)
        self.assertEqual(w["aus"], 2000.0, "6 und 7 (Eküri) sind beide richtig -> 2 Kolon")
        w = {"t": "altili", "legs": legs, "sel": [[1], [2], [3], [4], [8], [6]], "misli": 1}
        W.altili_auswerten(w, idx)
        self.assertEqual((w["beine"], w["st"], w["aus"]), (5, "verloren", 0.0))

    def test_de(self):
        r = {"id": "DE-1", "erg": 1, "quoten": {"zweier": 103.3, "dreier": 930.4},
             "p": [{"nr": 10, "pl": 1}, {"nr": 8, "pl": 2}, {"nr": 3, "pl": 3}, {"nr": 1, "pl": 4}]}
        w = {"t": "zweier", "tip": [10, 8], "e": 10}
        W.de_auswerten(w, r)
        self.assertEqual((w["st"], w["aus"]), ("gewonnen", 1033.0))
        w = {"t": "dreier", "tip": [10, 3, 8], "e": 10}
        W.de_auswerten(w, r)
        self.assertEqual(w["st"], "verloren")
        w = {"t": "dreier", "tip": [10, 8, 3], "e": 10}
        W.de_auswerten(w, dict(r, quoten=None))
        self.assertEqual((w["st"], w["aus"]), ("treffer_ohne_quote", None), "ohne Quote kein erfundener Betrag")

    def test_quoten_lesen(self):
        q = de_aktuell.quoten("Quoten zu 1 €: Siegwette 15,5 - Platzwette 4,1 / 3,9 / 3,4 - Zweierwette 1.103,3 - Dreierwette 930,4 ZEIT DES RENNENS: 1:14,69")
        self.assertEqual(q, {"sieg": 15.5, "platz": [4.1, 3.9, 3.4], "zweier": 1103.3, "dreier": 930.4})


class LiveTest(unittest.TestCase):
    def daten(self):
        alt = []
        for k in range(30):  # Vergangenheit für Form und Jockeyquoten
            d = (dt.date(2026, 11, 1) + dt.timedelta(days=k)).isoformat()
            for nr in range(1, 9):
                random.seed(k * 10 + nr)
                s = random.randint(1, 10)
                alt.append(rennen(f"TR-izmir-{d}-{nr}", d, "izmir", nr, f"{13 + nr}:00", feld(10, s, s % 10 + 1), erg=True,
                                  bs=[["İKİLİ", f"{s}/{s % 10 + 1}", 12.5]]))
        tag = [rennen(f"TR-izmir-2026-12-20-{nr}", "2026-12-20", "izmir", nr, f"{13 + nr}:30", feld(10)) for nr in range(1, 9)]
        return alt + tag

    def mit_agf(self, tr):
        for r in tr:
            if r["d"] == "2026-12-20":
                for p in r["p"]:
                    p["agf"] = 85.0 if p["nr"] == 3 else 15.0 / (len(r["p"]) - 1)
        return tr

    def test_auf_agf_warten(self):
        tr = self.daten()
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 19, 22, 0)})
        self.assertEqual(s, [], "Vortag ohne AGF: noch warten")
        d, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 20, 13, 50)})
        self.assertEqual(len(s), 1, "40 min vor dem 1. Rennen: ohne AGF festschreiben")
        alt = [w for w in d["tage"]["tr|2026-12-20|izmir"]["wetten"] if w["t"] == "altili"]
        self.assertTrue(all(w["agf"] is False and w["alpha"] == 100 for w in alt))

    def test_altili_mit_agf(self):
        tr = self.mit_agf(self.daten())
        d, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 19, 22, 0)})
        self.assertEqual(len(s), 1)
        alt = [w for w in d["tage"]["tr|2026-12-20|izmir"]["wetten"] if w["t"] == "altili"]
        self.assertTrue(all(w["agf"] is True for w in alt))
        self.assertEqual([w["alpha"] for w in alt], [50, 50, 50], "alle Kupons 50 % Modell + 50 % AGF")
        self.assertTrue(all(w["e"] < w["budget"] for w in alt))
        self.assertTrue(all(w["sel"][i][0] == 3 for w in alt for i in range(6)), "AGF-Favorit steht vorn")
        ik = [w for w in d["tage"]["tr|2026-12-20|izmir"]["wetten"] if w["t"] == "ikili"]
        self.assertEqual(len(ik), 8)
        self.assertTrue(all(w["agf"] is True and 3 in w["tip"] for w in ik), "İkili nutzt die AGF")

    def test_kleiner_kupon_nur_bei_genug_trefferchance(self):
        tr = self.daten()
        for r in tr:
            if r["d"] == "2026-12-20":
                for p in r["p"]:
                    p["agf"] = 10.0  # völlig offene Ayaks
        d, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 19, 22, 0)})
        alt = [w for w in d["tage"]["tr|2026-12-20|izmir"]["wetten"] if w["t"] == "altili"]
        self.assertEqual([w["budget"] for w in alt], [5000, 7500], "offener Tag: kleiner Kupon fällt weg")

    def test_einmal_festschreiben(self):
        tr = self.mit_agf(self.daten())
        d1, s1 = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 19, 22, 0), "de": dt.datetime(2026, 12, 19, 20, 0)})
        self.assertEqual(len(s1), 1)
        v = d1["tage"]["tr|2026-12-20|izmir"]
        self.assertEqual([w["budget"] for w in v["wetten"] if w["t"] == "altili"], [1000, 5000, 7500])
        self.assertEqual(len([w for w in v["wetten"] if w["t"] == "ikili"]), 8)
        self.assertEqual(v["hash"], W.tipp_hash(v["wetten"]))
        # Ergebnis kommt -> Tipps bleiben gleich, nur Auswertung kommt dazu
        for r in tr:
            if r["d"] == "2026-12-20":
                for p in r["p"]:
                    p["pl"] = p["nr"]
                r["erg"] = 1
                r["bs"] = [["İKİLİ", "1/2", 5.0]]
        d2, s2 = W.live(json.loads(json.dumps(d1)), tr, [], {"tr": dt.datetime(2026, 12, 20, 23, 0), "de": dt.datetime(2026, 12, 20, 22, 0)})
        self.assertEqual(s2, [])
        v2 = d2["tage"]["tr|2026-12-20|izmir"]
        self.assertEqual(v2["hash"], v["hash"])
        self.assertEqual(W.tipp_hash(v2["wetten"]), v["hash"])
        self.assertTrue(all(w["st"] != "offen" for w in v2["wetten"] if w["t"] == "ikili"))

    def test_fenster_2h_ab_22_12(self):
        """Ab 22.12.2026: frühestens 2 h vor dem 1. Rennen der Stadt festschreiben (nicht mehr am Vortag)."""
        tr = self.mit_agf(self.daten())
        for r in tr:  # gleicher Tag, aber am 22.12. (1. Rennen 14:30)
            if r["d"] == "2026-12-20":
                r["d"] = "2026-12-22"; r["id"] = r["id"].replace("2026-12-20", "2026-12-22")
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 21, 22, 0)})
        self.assertEqual(s, [], "Vortag: noch nicht")
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 22, 12, 29)})
        self.assertEqual(s, [], "2 h 1 min vorher: noch nicht")
        self.assertEqual(W.faellige({}, tr, [], [], {"tr": dt.datetime(2026, 12, 22, 12, 29)}), [])
        self.assertEqual(W.faellige({}, tr, [], [], {"tr": dt.datetime(2026, 12, 22, 12, 30)}), ["tr|2026-12-22|izmir"])
        d, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 22, 12, 30)})
        self.assertEqual(len(s), 1, "genau 2 h vorher: festschreiben")
        self.assertEqual(W.faellige(d, tr, [], [], {"tr": dt.datetime(2026, 12, 22, 12, 45)}), [], "schon festgeschrieben")
        self.assertEqual(W.faellige({}, tr, [], [], {"tr": dt.datetime(2026, 12, 22, 14, 15)}), [], "zu spät")

    def test_fenster_2h_ohne_agf(self):
        tr = self.daten()
        for r in tr:
            if r["d"] == "2026-12-20":
                r["d"] = "2026-12-22"; r["id"] = r["id"].replace("2026-12-20", "2026-12-22")
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 22, 12, 40)})
        self.assertEqual(s, [], "1 h 50 min vorher ohne AGF: noch auf die AGF warten")
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 22, 13, 5)})
        self.assertEqual(len(s), 1, "85 min vorher: ohne AGF festschreiben")

    def test_zu_spaet_und_zu_frueh(self):
        tr = self.daten()
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 20, 14, 15), "de": dt.datetime(2026, 12, 20, 12, 0)})
        self.assertEqual(s, [], "weniger als 20 min vor dem 1. Rennen: nicht mehr tippen")
        _, s = W.live({}, tr, [], {"tr": dt.datetime(2026, 12, 18, 12, 0), "de": dt.datetime(2026, 12, 18, 12, 0)})
        self.assertEqual(s, [], "zwei Tage vorher: noch nicht")


class ModellTest(unittest.TestCase):
    def test_paar_summe(self):
        p = [0.5, 0.3, 0.2]
        s = sum(p_paar_sirasiz(p, i, j) for i in range(3) for j in range(i + 1, 3))
        self.assertAlmostEqual(s, 1.0)

    @unittest.skipUnless(shutil.which("node"), "node fehlt")
    def test_gleich_wie_app_js(self):
        tr = LiveTest().daten()
        for r in tr[:40]:  # etwas Programm-Daten wie bei yenibeygir
            for p in r["p"]:
                p["form"] = "K3K1Ç5"; p["hp"] = 40 + p["nr"]; p["kgs"] = 30 + p["nr"] * 10
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "r.json"
            f.write_text(json.dumps(tr, ensure_ascii=False), encoding="utf-8")
            out = subprocess.run(["node", str(ROOT / "tests" / "modell_vergleich.js"), str(f)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(out.returncode, 0, out.stderr)
            js = json.loads(out.stdout)
        m = Modell(tr)
        for r in tr:
            py = m.bewerte(r, alpha=100)
            for a, b in zip(js[r["id"]], py):
                self.assertAlmostEqual(a[1], b["pModell"], places=9)
                self.assertAlmostEqual(a[3], b["score"], places=9)


if __name__ == "__main__":
    unittest.main()
