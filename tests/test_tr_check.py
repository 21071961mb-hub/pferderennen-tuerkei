"""Gegenprüfung mit bayganyan.com (selbst gebaute Beispielseite, erfundene Namen, ohne Internet)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import tr_check  # noqa: E402


def flach(obj) -> list:
    """Objekt im Nuxt-Format (devalue) ablegen: jede Struktur verweist per Index auf ihre Teile."""
    liste: list = []

    def ab(o):
        i = len(liste)
        liste.append(None)
        if isinstance(o, dict):
            liste[i] = {k: ab(v) for k, v in o.items()}
        elif isinstance(o, list):
            liste[i] = [ab(v) for v in o]
        else:
            liste[i] = o
        return i
    ab(obj)
    return liste


def seite(pferde_r1, ergebnis=False) -> str:
    daten = {"data": {"agf-hub2-2026-12-19": {"blocks": [{"city": {"key": "ADANA"}, "sixes": [{"no": 1, "closes_at": "2026-12-19T14:30:00+03:00",
             "legs": [{"leg": 1, "race_no": 1, "is_result": ergebnis, "horses": pferde_r1}]}]}]}}}
    return '<html><script type="application/json" id="__NUXT_DATA__">' + json.dumps(flach(daten), ensure_ascii=False) + "</script></html>"


def tr_daten():
    return {"rennen": [{"id": "TR-adana-20261219-1430", "d": "2026-12-19", "b": "adana", "nr": 1, "p": [
        {"nr": 1, "n": "DENEME YILDIZI", "j": "MEHMET ALİ KORKMAZ"},
        {"nr": 2, "n": "RÜZGAR KIZI", "j": "AYŞE TEST"},
        {"nr": 3, "n": "ÖRNEK AT", "j": "SALİH ÖRNEK", "st": "nichtstarter"}]}]}


class TrCheck(unittest.TestCase):
    def test_uebereinstimmung_und_agf(self):
        html = seite([{"no": 1, "name": "DENEME YILDIZI", "jockey": "M.A.KORKMAZ", "dropped": False, "agf": 40.5},
                      {"no": 2, "name": "RÜZGAR KIZI", "jockey": "A.TEST", "dropped": False, "agf": 59.5},
                      {"no": 3, "name": "ÖRNEK AT", "jockey": "S.ÖRNEK", "dropped": True, "agf": 0}])
        bg = tr_check.bg_rennen(html)
        self.assertIn(("2026-12-19", "adana", 1), bg)
        tr = tr_daten()
        z = tr_check.pruefen(tr, bg, "jetzt")
        self.assertEqual((z["verglichen"], z["mit_abweichung"]), (1, 0))
        self.assertTrue(tr["pruefung"]["TR-adana-20261219-1430"]["ok"])
        self.assertEqual(tr["rennen"][0]["p"][0]["agf"], 40.5)

    def test_abweichungen_werden_gemeldet(self):
        html = seite([{"no": 1, "name": "DENEME YILDIZI", "jockey": "MÜ.KORKMAZ", "dropped": False, "place": 2},
                      {"no": 2, "name": "BAŞKA AT", "jockey": "A.TEST", "dropped": False, "place": 1}], ergebnis=True)
        tr = tr_daten()
        tr["rennen"][0]["erg"] = 1
        tr["rennen"][0]["p"][0]["pl"] = 1
        z = tr_check.pruefen(tr, tr_check.bg_rennen(html), "jetzt")
        abw = tr["pruefung"]["TR-adana-20261219-1430"]["abw"]
        self.assertEqual(z["mit_abweichung"], 1)
        self.assertTrue(any("Jockey" in a for a in abw), abw)
        self.assertTrue(any("Pferd" in a for a in abw), abw)
        self.assertTrue(any("Platz" in a for a in abw), abw)

    def test_programmseite_uhrzeit_box_kilo(self):
        daten = {"data": {
            "h2-races-program-2026-12-19-adana": {"data": [
                {"run": {"key": 1}, "time": "14:45", "length": 1400, "type": {"text": "Kum"}, "is_result": False},
                {"run": {"key": 2}, "time": "15:00", "length": 1600, "type": {"text": "Kum"}, "is_result": False}]},
            "h2-programs-2026-12-19adana1": {"data": [
                {"number": 1, "start": 4, "is_dropped": False, "horse": {"name": "DENEME YILDIZI"}, "jockey": {"name": "M.A.KORKMAZ", "full_name": "MEHMET ALİ KORKMAZ", "kg": "57,5"}},
                {"number": 2, "start": 2, "is_dropped": False, "horse": {"name": "RÜZGAR KIZI"}, "jockey": {"name": "A.TEST", "full_name": "AYŞE TEST", "kg": "55"}}]}}}
        html = '<script id="__NUXT_DATA__" type="application/json">' + json.dumps(flach(daten), ensure_ascii=False) + "</script>"
        pg = tr_check.bg_programm(html)
        self.assertEqual(pg[("2026-12-19", "adana", 2)]["kopf"]["z"], "15:00")
        self.assertEqual(pg[("2026-12-19", "adana", 1)]["pferde"][1]["kg"], 57.5)
        tr = tr_daten()
        r = tr["rennen"][0]
        r.update({"z": "14:30", "dist": 1400, "boden": "Kum"})
        r["p"][0].update({"box": 4, "kg": 57.5})
        r["p"][1].update({"box": 3, "kg": 55})
        tr_check.pruefen(tr, tr_check.zusammen({}, pg), "jetzt")
        v = tr["pruefung"]["TR-adana-20261219-1430"]
        self.assertFalse(v["ok"])
        self.assertTrue(any(a.startswith("Uhrzeit 14:30 / 14:45") for a in v["abw"]), v["abw"])
        self.assertTrue(any("Box 3 / 2" in a for a in v["abw"]), v["abw"])
        self.assertFalse(any("Kilo" in a for a in v["abw"]), v["abw"])
        self.assertIn("Uhrzeit", v["f"])
        self.assertIn("Kilo", v["f"])

    def test_kuerzel(self):
        self.assertTrue(tr_check.kuerzel_passt("M.A.AKGÖBEK", "MEHMET ALİ AKGÖBEK"))
        self.assertTrue(tr_check.kuerzel_passt("SEV.BEKTAŞ", "SEVDA BEKTAŞ"))
        self.assertFalse(tr_check.kuerzel_passt("MÜ.ÇELİK", "MEHMET ÇELİK"))
        self.assertFalse(tr_check.kuerzel_passt("M.KAYA", "MEHMET YILMAZ"))


if __name__ == "__main__":
    unittest.main()
