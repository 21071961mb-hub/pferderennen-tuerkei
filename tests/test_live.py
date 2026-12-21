"""Tests für die Live-Ergebnisse am Renntag (scripts/live.py), ohne Internet, mit erfundenen Namen."""
import copy
import datetime as dt
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
FIX = ROOT / "tests" / "fixtures"

try:
    import bs4  # noqa: F401
    HAT_BS4 = True
except ImportError:
    HAT_BS4 = False


def lies(pfad):
    return (FIX / pfad).read_text(encoding="utf-8")


def ohne_ausschuettung(html):
    return re.sub(r'<div class="bahis_sonuc">.*?</div>', "", html, flags=re.S)


class Lader:
    def __init__(self, seiten):
        self.seiten, self.geladen, self.n, self.max = seiten, [], 0, 10

    def __call__(self, pfad):
        self.n += 1
        self.geladen.append(pfad)
        if pfad not in self.seiten:
            raise RuntimeError("HTTP 404: " + pfad)
        return self.seiten[pfad]


@unittest.skipUnless(HAT_BS4, "beautifulsoup4 fehlt")
class TrLive(unittest.TestCase):
    def setUp(self):
        import tr_aktuell
        self.m = tr_aktuell
        # Programm von heute (Adana 14:30 und 15:00), so wie es der 3-Stunden-Lauf morgens gespeichert hat
        prog = Lader({"/19-12-2026": lies("yb/programm_adana.html"), "/19-12-2026/istanbul": lies("yb/programm_adana.html")})
        self.basis = self.m.sammeln({"rennen": []}, dt.date(2026, 12, 19), dt.datetime(2026, 12, 19, 9, 0), prog)
        self.r1 = "TR-adana-20261219-1430"

    def test_endgueltig(self):
        _, _, rr = self.m.lies_rennen(lies("yb/sonuc_adana.html"), "2026-12-19")
        self.assertTrue(self.m.endgueltig(rr[0]))
        _, _, rr = self.m.lies_rennen(ohne_ausschuettung(lies("yb/sonuc_adana.html")), "2026-12-19")
        self.assertEqual(rr[0]["erg"], 1)                 # Plätze stehen schon da …
        self.assertFalse(self.m.endgueltig(rr[0]))        # … aber noch keine Ganyan-Ausschüttung

    def test_ist_offen(self):
        r = {"d": "2026-12-19", "z": "14:30", "erg": 0}
        self.assertFalse(self.m.ist_offen(r, dt.datetime(2026, 12, 19, 14, 49)))   # erst 19 Minuten
        self.assertTrue(self.m.ist_offen(r, dt.datetime(2026, 12, 19, 14, 50)))
        self.assertFalse(self.m.ist_offen(r, dt.datetime(2026, 12, 19, 17, 31)))   # nach 3 h gibt live auf
        self.assertFalse(self.m.ist_offen(dict(r, erg=1), dt.datetime(2026, 12, 19, 15, 0)))
        self.assertFalse(self.m.ist_offen(dict(r, d="2026-12-18"), dt.datetime(2026, 12, 19, 15, 0)))

    def test_live_nur_die_eine_seite_und_endgueltig(self):
        d = copy.deepcopy(self.basis)
        lader = Lader({"/19-12-2026/adana/sonuclar": lies("yb/sonuc_adana.html")})
        neu = self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 14, 55), lader)
        # nur die Ergebnisseiten der Bahnen mit wartendem Rennen (im Beispiel hat auch "istanbul" Rennen um 14:30)
        self.assertEqual(lader.geladen, ["/19-12-2026/adana/sonuclar", "/19-12-2026/istanbul/sonuclar"])
        self.assertEqual([(x["id"], x["verz_min"]) for x in neu], [(self.r1, 25)])
        r = next(x for x in d["rennen"] if x["id"] == self.r1)
        self.assertEqual(r["erg"], 1)
        p = {x["id"]: x for x in r["p"]}
        self.assertEqual(p["test-yildizi"]["pl"], 2)
        self.assertEqual(p["test-yildizi"]["form"], "Ç8K0S2")                   # Programmdaten bleiben
        self.assertNotIn("jn", p["test-yildizi"])
        self.assertEqual(d["namen"]["ALİ DENEME"], "ALİ DENEME")
        r2 = next(x for x in d["rennen"] if x["id"] == "TR-adana-20261219-1500")
        self.assertEqual(r2["erg"], 0)
        # zweiter Lauf: Adana Rennen 1 ist fertig, Rennen 2 (15:00) erst ab 15:20 -> nichts zu laden
        d["rennen"] = [r for r in d["rennen"] if r["b"] == "adana"]
        lader2 = Lader({})
        self.assertEqual(self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 15, 10), lader2), [])
        self.assertEqual(lader2.geladen, [])

    def test_live_vorlaeufig_wird_nicht_uebernommen(self):
        d = copy.deepcopy(self.basis)
        lader = Lader({"/19-12-2026/adana/sonuclar": ohne_ausschuettung(lies("yb/sonuc_adana.html"))})
        self.assertEqual(self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 14, 55), lader), [])
        self.assertEqual(next(x for x in d["rennen"] if x["id"] == self.r1)["erg"], 0)

    def test_live_vorlaeufig_wird_als_vorl_gemerkt(self):
        d = copy.deepcopy(self.basis)
        self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 14, 55),
                               Lader({"/19-12-2026/adana/sonuclar": ohne_ausschuettung(lies("yb/sonuc_adana.html"))}))
        r = next(x for x in d["rennen"] if x["id"] == self.r1)
        _, _, rr = self.m.lies_rennen(lies("yb/sonuc_adana.html"), "2026-12-19")
        einlauf = [p["nr"] for p in sorted(rr[0]["p"], key=lambda p: p.get("pl") or 99) if p.get("pl")]
        self.assertEqual(r["erg"], 0)                  # zählt nirgends …
        self.assertEqual(r["vorl"], einlauf)           # … wird aber als ⏳ angezeigt
        self.assertEqual(einlauf[:2], [2, 1])           # wie im Beispiel: Nr. 2 vor Nr. 1
        # Ausschüttung kommt: endgültiges Ergebnis ersetzt das Rennen, „vorl“ ist weg
        neu = self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 15, 5), Lader({"/19-12-2026/adana/sonuclar": lies("yb/sonuc_adana.html")}))
        self.assertEqual([x["id"] for x in neu], [self.r1])
        r = next(x for x in d["rennen"] if x["id"] == self.r1)
        self.assertEqual(r["erg"], 1)
        self.assertNotIn("vorl", r)

    def test_zweiter_versuch_bei_zeitueberschreitung(self):
        d = copy.deepcopy(self.basis)
        self.m.ZWEITER_VERSUCH_PAUSE = 0

        class Zickig(Lader):
            def __call__(self, pfad):
                if pfad.endswith("adana/sonuclar") and pfad not in self.geladen:
                    self.geladen.append(pfad); self.n += 1
                    raise RuntimeError("nicht erreichbar: Read timed out")
                return super().__call__(pfad)
        lader = Zickig({"/19-12-2026/adana/sonuclar": lies("yb/sonuc_adana.html")})
        neu = self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 14, 55), lader)
        self.assertEqual([x["id"] for x in neu], [self.r1])
        self.assertEqual(lader.geladen.count("/19-12-2026/adana/sonuclar"), 2)
        self.assertEqual(lader.geladen.count("/19-12-2026/istanbul/sonuclar"), 1)   # 404 wird nicht wiederholt

    def test_voller_lauf_heute_nur_endgueltig(self):
        seiten = {"/19-12-2026": lies("yb/programm_adana.html"), "/19-12-2026/istanbul": lies("yb/programm_adana.html"),
                  "/19-12-2026/adana/sonuclar": ohne_ausschuettung(lies("yb/sonuc_adana.html"))}
        d = self.m.sammeln({"rennen": []}, dt.date(2026, 12, 19), dt.datetime(2026, 12, 19, 15, 10), Lader(seiten))
        r = next(x for x in d["rennen"] if x["id"] == self.r1)
        self.assertEqual(r["erg"], 0)
        self.assertTrue(r.get("vorl"))                  # auch der volle Lauf zeigt den vorläufigen Einlauf

    def test_protokoll(self):
        d = copy.deepcopy(self.basis)
        self.m.live_ergebnisse(d, dt.datetime(2026, 12, 19, 14, 55), Lader({"/19-12-2026/adana/sonuclar": lies("yb/sonuc_adana.html")}))
        neu = {"rennen": d["rennen"]}
        self.m.ergebnis_protokoll(self.basis, neu, dt.datetime(2026, 12, 19, 14, 55))
        self.assertEqual(neu["live_log"][self.r1]["verz_min"], 25)


@unittest.skipUnless(HAT_BS4, "beautifulsoup4 fehlt")
class DeLive(unittest.TestCase):
    def setUp(self):
        import de_aktuell
        self.m = de_aktuell
        self.alt = {"rennen": [{"id": "DE-1370770", "d": "2026-12-13", "z": "10:45", "nr": 1, "bahn": "Dortmund", "b": "dortmund",
                                "name": "Preis der Beispiel-App mit sehr langem Namen", "erg": 0,
                                "src": "https://www.deutscher-galopp.de/gr/renntage/rennen.php?id=1370770&d=20261213&s=S",
                                "p": [{"n": "Nebelreiter (IRE)", "nr": 6}]}]}

    def test_endgueltig(self):
        self.assertTrue(self.m.endgueltig(self.m.lies_rennen(lies("de/ergebnis.html"))))
        vorl = lies("de/ergebnis.html").replace("Status: Ergebnis", "Status: Vorläufiges Ergebnis")
        r = self.m.lies_rennen(vorl)
        self.assertEqual(r["erg"], 1)
        self.assertFalse(self.m.endgueltig(r))
        self.assertFalse(self.m.endgueltig(self.m.lies_rennen(lies("de/starter.html"))))

    def test_live(self):
        d = copy.deepcopy(self.alt)
        geladen = []

        def holen(url):
            geladen.append(url)
            return lies("de/ergebnis.html")
        self.assertEqual(self.m.live_ergebnisse(d, dt.datetime(2026, 12, 13, 11, 0), holen), [])  # erst 15 Min
        neu = self.m.live_ergebnisse(d, dt.datetime(2026, 12, 13, 11, 7), holen)
        self.assertEqual(geladen, [self.alt["rennen"][0]["src"][:-1] + "R"])
        self.assertEqual([(x["id"], x["verz_min"]) for x in neu], [("DE-1370770", 22)])
        r = d["rennen"][0]
        self.assertEqual((r["id"], r["erg"], r["nr"], r["b"]), ("DE-1370770", 1, 1, "dortmund"))
        self.assertEqual([p.get("pl") for p in r["p"]][:4], [1, 2, 3, 4])

    def test_live_vorlaeufig(self):
        d = copy.deepcopy(self.alt)
        vorl = lies("de/ergebnis.html").replace("Status: Ergebnis", "Status: Vorläufiges Ergebnis")
        self.assertEqual(self.m.live_ergebnisse(d, dt.datetime(2026, 12, 13, 11, 7), lambda u: vorl), [])
        self.assertEqual(d["rennen"][0]["erg"], 0)
        self.assertEqual(d["rennen"][0]["vorl"][:1], [p["nr"] for p in self.m.lies_rennen(vorl)["p"] if p.get("pl") == 1])

    def test_zweiter_versuch(self):
        d = copy.deepcopy(self.alt)
        self.m.ZWEITER_VERSUCH_PAUSE = 0
        aufrufe = []

        def holen(url, timeout=30):
            aufrufe.append(timeout)
            if len(aufrufe) == 1:
                raise RuntimeError("nicht erreichbar: " + url)
            return lies("de/ergebnis.html")
        neu = self.m.live_ergebnisse(d, dt.datetime(2026, 12, 13, 11, 7), holen)
        self.assertEqual(aufrufe, [30, 60])            # 2. Versuch mit längerer Wartezeit
        self.assertEqual([x["id"] for x in neu], ["DE-1370770"])


class Modus(unittest.TestCase):
    def test_modus(self):
        import live
        j = dt.datetime(2026, 12, 19, 15, 0)
        self.assertEqual(live.modus_bestimmen("workflow_dispatch", "", {}, j, 0)[0], "voll")
        self.assertEqual(live.modus_bestimmen("workflow_dispatch", "live", {}, j, 0)[0], "live")
        self.assertEqual(live.modus_bestimmen("schedule", "", {}, j, 0)[0], "voll")                       # unbekannt
        frisch = {"voll": "2026-12-19 13:00 UTC"}
        self.assertEqual(live.modus_bestimmen("schedule", "", frisch, j, 2)[0], "live")
        self.assertEqual(live.modus_bestimmen("schedule", "", frisch, j, 0)[0], "nichts")
        self.assertEqual(live.modus_bestimmen("schedule", "", frisch, j, 2, 1)[0], "tipps")              # Festschreiben vor Live
        self.assertEqual(live.modus_bestimmen("workflow_dispatch", "tipps", {}, j, 0)[0], "tipps")
        alt = {"voll": "2026-12-19 12:15 UTC"}
        self.assertEqual(live.modus_bestimmen("schedule", "", alt, j, 2)[0], "voll")                     # 2 h 45 min her


class Tagesplan(unittest.TestCase):
    """Renntag-Wächter: vom ersten Start bis letzter Start + 40 Min offen (Zeiten in UTC)."""
    def setUp(self):
        import live
        self.live = live
        # Türkei 13:30 und 22:00 Ortszeit (= 10:30 / 19:00 UTC), Deutschland 13:00 (= 12:00 UTC); gestern zählt nicht
        self.tr = {"rennen": [{"d": "2026-12-19", "z": "13:30", "erg": 1}, {"d": "2026-12-19", "z": "22:00", "erg": 0},
                              {"d": "2026-12-18", "z": "23:30", "erg": 0}]}
        self.de = {"rennen": [{"d": "2026-12-19", "z": "13:00", "erg": 1, "src": "x"}]}

    def plan(self, h, m, tr=None, de=None):
        return self.live.tagesplan(self.tr if tr is None else tr, self.de if de is None else de,
                                   dt.datetime(2026, 12, 19, h, m))

    def test_zeiten_in_utc(self):
        p = self.plan(9, 0)
        self.assertEqual((p["zustand"], p["erster"], p["letzter"], p["ende"]), ("vor_start", "10:30", "19:00", "19:40"))

    def test_laeuft_und_ende(self):
        self.assertEqual(self.plan(12, 0)["zustand"], "laeuft")
        self.assertEqual(self.plan(19, 40)["zustand"], "laeuft")
        self.assertEqual(self.plan(19, 41)["zustand"], "laeuft")   # 22:00-Rennen wartet noch (offen) -> bleibt offen
        tr = copy.deepcopy(self.tr)
        tr["rennen"][1]["erg"] = 1
        self.assertEqual(self.plan(19, 41, tr=tr)["zustand"], "vorbei")

    def test_waechter_noetig(self):
        def noetig(h, m, **k):
            return self.live.waechter_noetig(self.plan(h, m, **k), dt.datetime(2026, 12, 19, h, m))
        self.assertFalse(noetig(7, 59))   # erster Start 10:30 UTC, mehr als 2,5 h vorher
        self.assertTrue(noetig(8, 0))
        self.assertTrue(noetig(12, 0))
        self.assertFalse(noetig(12, 0, tr={"rennen": []}, de={"rennen": []}))

    def test_hongkong_zaehlt_mit(self):
        hk = {"rennen": [{"d": "2026-12-19", "z": "12:30", "erg": 0}, {"d": "2026-12-19", "z": "17:00", "erg": 0}]}   # 04:30 / 09:00 UTC
        leer = {"rennen": []}
        p = self.live.tagesplan(leer, leer, dt.datetime(2026, 12, 19, 4, 49), hk)
        self.assertEqual((p["zustand"], p["offen"], p["erster"]), ("laeuft", 0, "04:30"))
        self.assertEqual(self.live.tagesplan(leer, leer, dt.datetime(2026, 12, 19, 4, 50), hk)["offen"], 1)

    def test_push_vom_pc_wie_geplant(self):
        j = dt.datetime(2026, 12, 19, 14, 0)
        frisch = {"voll": "2026-12-19 13:00 UTC"}
        self.assertEqual(self.live.modus_bestimmen("push", "", frisch, j, 0)[0], "nichts")
        self.assertEqual(self.live.modus_bestimmen("push", "", frisch, j, 1)[0], "live")
        self.assertEqual(self.live.modus_bestimmen("push", "", frisch, j, 1, 1)[0], "tipps")
        self.assertEqual(self.live.modus_bestimmen("push", "", {"voll": "2026-12-19 11:00 UTC"}, j, 0)[0], "voll")

    def test_kein_renntag(self):
        self.assertEqual(self.plan(12, 0, tr={"rennen": []}, de={"rennen": []})["zustand"], "kein_renntag")


if __name__ == "__main__":
    unittest.main()
