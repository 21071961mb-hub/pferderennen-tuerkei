"""Tests für den Abruf Türkei von yenibeygir.com (mit gekürzten Beispielseiten, erfundene Namen, ohne Internet)."""
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
FIX = ROOT / "tests" / "fixtures" / "yb"

try:
    import bs4  # noqa: F401
    HAT_BS4 = True
except ImportError:
    HAT_BS4 = False


def lies(name):
    return (FIX / name).read_text(encoding="utf-8")


class FalscherLader:
    """Statt Internet: Adresse -> Beispielseite. Merkt sich, was geladen wurde."""

    def __init__(self, seiten, max_seiten=60):
        self.seiten, self.max, self.n, self.geladen = seiten, max_seiten, 0, []

    def __call__(self, pfad):
        import tr_aktuell
        if self.n >= self.max:
            raise tr_aktuell.Grenze(pfad)
        self.n += 1
        self.geladen.append(pfad)
        if pfad not in self.seiten:
            raise RuntimeError("HTTP 404: " + pfad)
        return lies(self.seiten[pfad])


@unittest.skipUnless(HAT_BS4, "beautifulsoup4 fehlt")
class TrAktuell(unittest.TestCase):
    def setUp(self):
        import tr_aktuell
        self.m = tr_aktuell

    def test_hilfen(self):
        m = self.m
        self.assertEqual(m.tr_slug("Şanlıurfa"), "sanliurfa")
        self.assertEqual(m.pferd_id("İZMİR KARTALI"), "izmir-kartali")
        self.assertEqual(m.pferd_id("FLYING JO (IRE)"), "flying-jo")
        self.assertEqual(m.person_key("MERT UYAR"), "MERT UYAR")
        self.assertEqual(m.person_key("F.S.M.SANSAR"), "F.S.M.SANSAR")
        # verschiedene Jockeys mit gleichem Nachnamen dürfen nicht zusammenfallen
        ks = {m.person_key(n) for n in ("MEHMET ÇELİK", "MÜSLÜM ÇELİK", "MEHMET SALİH ÇELİK")}
        self.assertEqual(len(ks), 3)
        self.assertEqual(m.zeit_s("1.23.12"), 83.12)
        self.assertEqual(m.zahl("₺545.000"), 545000)
        self.assertEqual(m.zahl("57,5"), 57.5)
        self.assertEqual(m.laengen("Yarım B"), 0.5)
        self.assertEqual(m.laengen("1,5 B"), 1.5)
        self.assertEqual(m.laengen("Boyun"), 0.3)
        self.assertEqual(m.tr_datum("2026-12-19"), "19-12-2026")

    def test_programm(self):
        bahn, alle, rennen = self.m.lies_rennen(lies("programm_adana.html"), "2026-12-19")
        self.assertEqual(bahn, "adana")
        self.assertEqual(alle, ["adana", "istanbul", "paris"])
        self.assertEqual([(r["nr"], r["z"], r["dist"], r["boden"], r["erg"]) for r in rennen],
                         [(1, "14:30", 1300, "Kum", 0), (2, "15:00", 1500, "Sentetik", 0)])
        self.assertEqual(rennen[0]["kat"], "Maiden/DHÖW, 3 Yaşlı Araplar")
        self.assertEqual(rennen[0]["preis"], 545000)
        p = rennen[0]["p"][0]
        self.assertEqual((p["n"], p["nr"], p["a"], p["g"], p["kg"], p["box"], p["hp"], p["kgs"]),
                         ("TEST YILDIZI", 1, 3, "e", 57.5, 7, 32, 13))
        self.assertEqual((p["jn"], p["tn"], p["o"], p["v"], p["m"], p["ausr"]),
                         ("ALİ DENEME", "İSMAİL HOCA", "Veli Sahip", "BABA AT (USA)", "ANA KISRAK", "K GKR"))
        self.assertEqual(p["form"], "Ç8K0S2")  # Boden aus der Farbe, 0 = 10. oder schlechter
        q = rennen[0]["p"][1]
        self.assertEqual(q["jn"], "AYŞE KOŞAR")  # ohne title: Name groß (türkisch)
        self.assertNotIn("form", q)

    def test_ergebnis(self):
        bahn, alle, rennen = self.m.lies_rennen(lies("sonuc_adana.html"), "2026-12-19")
        self.assertEqual((bahn, alle), ("adana", ["adana", "istanbul"]))
        r = rennen[0]
        self.assertEqual(r["erg"], 1)
        self.assertEqual(r["zust"], "Normal")
        sieger, zweiter, ns = r["p"]
        self.assertEqual((sieger["n"], sieger["pl"], sieger["nr"], sieger["zs"], sieger["gy"], sieger["agf"], sieger["ab"]),
                         ("ÖRNEK KIZ", 1, 2, 83.12, 4.2, 18.91, 0.5))
        self.assertEqual((zweiter["pl"], zweiter["kg"], zweiter["ab"]), (2, 57.5, 1.5))
        self.assertEqual((ns["n"], ns["st"]), ("KOŞMAYAN", "nichtstarter"))
        self.assertNotIn("pl", ns)

    def test_sammeln_und_archiv(self):
        heute = dt.date(2026, 12, 19)
        seiten = {"/19-12-2026": "programm_adana.html", "/19-12-2026/istanbul": "programm_adana.html",
                  "/19-12-2026/adana/sonuclar": "sonuc_adana.html"}
        lader = FalscherLader(seiten)
        jetzt = dt.datetime(2026, 12, 19, 15, 10)  # erstes Rennen (14:30) ist vorbei
        d = self.m.sammeln({"rennen": []}, heute, jetzt, lader)
        self.assertNotIn("/19-12-2026/paris", lader.geladen)  # Ausland wird nicht geladen
        adana = [r for r in d["rennen"] if r["b"] == "adana" and r["d"] == "2026-12-19"]
        self.assertEqual([r["id"] for r in adana], ["TR-adana-20261219-1430", "TR-adana-20261219-1500"])
        r1 = adana[0]
        self.assertEqual(r1["erg"], 1)
        self.assertEqual(r1["bn"], "Adana")
        p = {x["id"]: x for x in r1["p"]}
        # Ergebnis ergänzt, Programmdaten (Form) behalten
        self.assertEqual((p["test-yildizi"]["pl"], p["test-yildizi"]["form"], p["test-yildizi"]["j"]), (2, "Ç8K0S2", "ALİ DENEME"))
        self.assertEqual(p["test-yildizi"]["t"], "İSMAİL HOCA")
        self.assertNotIn("jn", p["test-yildizi"])  # volle Namen nur in der Namen-Tabelle
        self.assertEqual(d["namen"]["ALİ DENEME"], "ALİ DENEME")
        self.assertEqual(adana[1]["erg"], 0)
        self.assertIn("2026-12-19", d["tage"])
        # zweiter Lauf am nächsten Tag: Ergebnis vom 19. bleibt im Archiv, Adana-Ergebnisse sind nicht vollständig
        # (Rennen 2 fehlt) -> werden noch einmal versucht; nichts geht verloren
        lader2 = FalscherLader({})
        d2 = self.m.sammeln(d, dt.date(2026, 12, 20), dt.datetime(2026, 12, 20, 9, 0), lader2)
        ids = {r["id"] for r in d2["rennen"]}
        self.assertIn("TR-adana-20261219-1430", ids)
        self.assertNotIn("TR-adana-20261219-1500", ids)  # Programm ohne Ergebnis von gestern fällt weg
        self.assertIn("/19-12-2026/adana/sonuclar", lader2.geladen)
        self.assertEqual(d2["fehler"], len([x for x in lader2.geladen]))  # alle Seiten fehlen hier -> alles Fehler

    def test_grenze(self):
        lader = FalscherLader({"/19-12-2026": "programm_adana.html"}, max_seiten=1)
        d = self.m.sammeln({"rennen": []}, dt.date(2026, 12, 19), dt.datetime(2026, 12, 19, 9, 0), lader)
        self.assertEqual(lader.n, 1)
        self.assertEqual(len([r for r in d["rennen"] if r["b"] == "adana"]), 2)

    def test_ergebnis_wird_nicht_durch_programm_ersetzt(self):
        alt = {"rennen": [{"id": "TR-adana-20261219-1430", "d": "2026-12-19", "b": "adana", "nr": 1, "z": "14:30", "erg": 1,
                           "p": [{"id": "test-yildizi", "n": "TEST YILDIZI", "pl": 1}]}]}
        lader = FalscherLader({"/19-12-2026": "programm_adana.html"})
        d = self.m.sammeln(alt, dt.date(2026, 12, 19), dt.datetime(2026, 12, 19, 9, 0), lader)
        r = [x for x in d["rennen"] if x["id"] == "TR-adana-20261219-1430"][0]
        self.assertEqual((r["erg"], r["p"][0]["pl"]), (1, 1))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAT_BS4, "beautifulsoup4 fehlt")
class Ausschuettungen(unittest.TestCase):
    """bahis_sonuc unter einem Rennen: Ganyan, İkili, 6'lı Ganyan mit Tevzi und Zahl der Gewinner."""

    def test_bahis(self):
        from bs4 import BeautifulSoup
        import tr_aktuell
        html = ('<div id="kosu_8"><div class="bahis_sonuc">'
                '<span>GANYAN(2): 2,15 &#x20BA;</span>'
                '<span>2. 6&#x27;LI GANYAN(2/10/5/8/4/2): 41.408,65 &#x20BA; (Tevzi: 20.745.753 &#x20BA; &#xB7; 501 bilen)</span>'
                '<span>&#x130;K&#x130;L&#x130;(2/11): 21,35 &#x20BA;</span>'
                '<span>SIRALI &#x130;K&#x130;L&#x130;(2/11): 27,00 &#x20BA;</span>'
                '<span>Kaydedilmedi</span></div></div>')
        bs = tr_aktuell._bahis(BeautifulSoup(html, "html.parser").find("div", id="kosu_8"))
        self.assertEqual(bs[0], ["GANYAN", "2", 2.15])
        self.assertEqual(bs[1], ["2. 6'LI GANYAN", "2/10/5/8/4/2", 41408.65, 20745753, 501])
        self.assertEqual(bs[2], ["İKİLİ", "2/11", 21.35])
        self.assertEqual(bs[3], ["SIRALI İKİLİ", "2/11", 27])
        self.assertEqual(len(bs), 4)

    def test_ohne_block(self):
        from bs4 import BeautifulSoup
        import tr_aktuell
        self.assertIsNone(tr_aktuell._bahis(BeautifulSoup("<div></div>", "html.parser").div))
