"""USA (scripts/us_aktuell.py). Alle Daten hier sind erfunden."""
import datetime as dt
import json
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import us_aktuell as U  # noqa: E402

UTC = dt.timezone.utc


def roh(code="r1", start="2026-12-30T19:15:00Z", tag="2026-12-30", bahn="Delta Downs", n=6, fertig=False, name="Race 3", ml=False):
    pf = []
    for i in range(1, n + 1):
        p = {"code": f"{code}h{i}", "race_code": code, "horse_name": f"Testpferd {code} {i}", "number": str(i), "weight": "120",
             "jockey": {"name": f"A B Reiter{i}"}, "trainer": {"name": f"C Trainer{i}"}}
        if ml:
            p["morning_line"] = {"decimal": 1.5 + i}
        if fertig:
            p["status"] = "finished"
            p["result"] = {"position": i, "distance": "1 1/2" if i > 1 else None, "sp_decimal": 2.0 + i, "time": "1:12.40" if i == 1 else None,
                           "payouts": {1: {"win": 7.2, "place": 3.6, "show": 2.4}, 2: {"place": 4.0, "show": 2.6}, 3: {"show": 3.0}}.get(i)}
        pf.append(p)
    return {"code": code, "race_name": name, "distance": "6 Furlongs", "surface": "Dirt", "purse": "$21000", "start_utc": start,
            "race_type": {"kind": "x", "label": "Claiming"}, "meeting": {"name": bahn, "date": tag}, "runners_count": n,
            "results_final": fertig, "runners": pf}


class Umrechnen(unittest.TestCase):
    def test_distanz(self):
        for s, m in (("6 Furlongs", 1207), ("6 1/2 Furlongs", 1308), ("1 Mile", 1609), ("1 Mile 70 Yards", 1673), ("1 1/16 Miles", 1710),
                     ("400 Yards", 366), ("About 5 Furlongs", 1006), ("", None), (None, None)):
            self.assertEqual(U.meter(s), m, s)

    def test_rennen(self):
        r = U.rennen(roh(fertig=True))
        self.assertEqual((r["d"], r["z"], r["tz"], r["nr"], r["dist"], r["boden"], r["preis"], r["erg"]),
                         ("2026-12-30", "13:15", "America/Chicago", 3, 1207, "Sand", 21000, 1))
        self.assertEqual(r["p"][0]["kg"], 54.4)
        self.assertEqual([p.get("ab") for p in r["p"][:3]], [0.0, 1.5, 3.0])
        self.assertEqual(r["quoten"]["sieg"], [["1", 3.6]])
        self.assertEqual(r["quoten"]["platz"], [["1", 1.8], ["2", 2.0]])
        self.assertEqual(r["zeit_s"], 72.4)

    def test_abendrennen_und_unbekannte_bahn(self):
        r = U.rennen(roh(start="2026-12-31T02:30:00Z", bahn="Turf Paradise"))
        self.assertEqual((r["d"], r["z"]), ("2026-12-30", "19:30"))
        r = U.rennen(roh(start="2026-12-31T05:30:00Z", bahn="Neue Bahn"))   # New York wäre schon der 31.
        self.assertEqual((r["d"], r["tz"]), ("2026-12-30", "America/Chicago"))

    def test_gekoppelt_und_nichtstarter(self):
        x = roh()
        x["runners"][1]["number"] = "1A"
        x["runners"][2]["status"] = "non_runner"
        r = U.rennen(x)
        self.assertTrue(all("box" not in p for p in r["p"]))
        self.assertEqual([p.get("st") for p in r["p"] if p["n"].endswith(" 3")], ["NS"])

    def test_zusammen(self):
        karte, erg = U.rennen(roh(ml=True)), U.rennen(roh(fertig=True))
        z = U.zusammen(karte, erg)
        self.assertEqual((z["erg"], z["p"][0]["ml"], z["p"][0]["pl"]), (1, 2.5, 1))
        self.assertEqual(U.zusammen(z, karte), z)            # Ergebnis geht nicht verloren
        teil = roh(); teil["runners"] = teil["runners"][:2]
        self.assertEqual(len(U.zusammen(karte, U.rennen(teil))["p"]), 6)


class FalscheApi:
    """Antwortet wie Api, zählt Abrufe."""
    def __init__(self, tage, gesperrt=()):
        self.tage, self.gesperrt, self.abrufe, self.rest, self.grenze, self.fragen = tage, gesperrt, 0, None, 99, []

    def rennen(self, tag):
        self.abrufe += 1; self.fragen.append(tag)
        if tag in self.gesperrt:
            raise U.NichtImPlan("PLAN")
        return json.loads(json.dumps(self.tage.get(tag, [])))

    def pferde_dazu(self, liste):
        for r in liste:
            self.abrufe += 1
            r["runners"] = next(x for t in self.tage.values() for x in t if x["code"] == r["code"])["runners"]


class Ablauf(unittest.TestCase):
    def lauf(self, daten, wann, tage, gesperrt=()):
        apis = []
        def neu():
            apis.append(FalscheApi(tage, gesperrt)); return apis[-1]
        return U.lauf(daten, lambda: wann, neu), apis

    def test_ein_tag(self):
        d, karte = {"rennen": []}, {"2026-12-30": [roh()]}
        self.assertFalse(self.lauf(d, dt.datetime(2026, 12, 30, 9, 0, tzinfo=UTC), karte)[0])
        ok, a = self.lauf(d, dt.datetime(2026, 12, 30, 13, 50, tzinfo=UTC), karte)
        self.assertTrue(ok); self.assertEqual((len(d["rennen"]), len(d["plan"])), (0, 1))
        self.assertEqual(a[0].fragen, ["2026-12-30"])
        self.assertFalse(self.lauf(d, dt.datetime(2026, 12, 30, 17, 40, tzinfo=UTC), karte)[0])     # 95 Minuten vorher
        self.assertTrue(self.lauf(d, dt.datetime(2026, 12, 30, 17, 50, tzinfo=UTC), karte)[0])
        self.assertEqual((len(d["rennen"]), len(d["plan"])), (1, 0))
        self.assertFalse(self.lauf(d, dt.datetime(2026, 12, 30, 18, 20, tzinfo=UTC), karte)[0])
        ok, a = self.lauf(d, dt.datetime(2026, 12, 31, 13, 50, tzinfo=UTC), {})
        self.assertEqual(a[0].fragen, ["2026-12-31"])        # gratis: nie nach vergangenen Tagen fragen
        self.assertEqual(d["ergebnisse"], 0)

    @mock.patch.dict("os.environ", {"US_ERGEBNISSE": "1"})
    def test_ergebnisse_bezahlt(self):
        d = {"rennen": [U.rennen(roh())]}
        fertig = roh(fertig=True); fertig["status"] = "FT"
        ok, a = self.lauf(d, dt.datetime(2026, 12, 31, 13, 50, tzinfo=UTC), {"2026-12-30": [fertig]})
        self.assertEqual(a[0].fragen, ["2026-12-31", "2026-12-30"])
        self.assertEqual(d["rennen"][0]["erg"], 1)

    @mock.patch.dict("os.environ", {"US_ERGEBNISSE": "1"})
    def test_ergebnisse_gesperrt(self):
        d = {"rennen": [U.rennen(roh())]}
        self.lauf(d, dt.datetime(2026, 12, 31, 13, 50, tzinfo=UTC), {}, {"2026-12-30"})
        self.assertEqual(d["erg_gesperrt"], "2026-12-31"); self.assertEqual(len(d["rennen"]), 1)
        self.assertIn("liste", d["zaehler"]["fertig"])

    def test_grenze_ab_2027(self):
        self.assertEqual((U.tagesgrenze(dt.date(2026, 12, 31)), U.tagesgrenze(dt.date(2027, 1, 1))), (99, 29))


class Archiv(unittest.TestCase):
    def test_karten_bleiben_erhalten(self):
        import gzip, tempfile
        with tempfile.TemporaryDirectory() as t:
            ordner = Path(t) / "archiv"
            d = {"rennen": [U.rennen(roh()), U.rennen(roh("r2", start="2027-01-01T18:00:00Z", tag="2027-01-01"))]}
            self.assertEqual(U.archivieren(d, ordner), 2)
            self.assertEqual(sorted(x.name for x in ordner.iterdir()), ["karten-2026-12.json.gz", "karten-2027-01.json.gz"])
            roh_vorher = (ordner / "karten-2026-12.json.gz").read_bytes()
            self.assertEqual(U.archivieren(d, ordner), 0)                       # nichts Neues -> Datei unverändert
            self.assertEqual((ordner / "karten-2026-12.json.gz").read_bytes(), roh_vorher)
            d["rennen"] = d["rennen"][1:]                                         # Webseite hat die alte Karte verworfen
            d["rennen"][0]["p"][0]["st"] = "nichtstarter"
            self.assertEqual(U.archivieren(d, ordner), 1)
            dez = json.loads(gzip.decompress((ordner / "karten-2026-12.json.gz").read_bytes()))
            self.assertEqual(len(dez["rennen"]), 1)                              # bleibt im Archiv
            jan = json.loads(gzip.decompress((ordner / "karten-2027-01.json.gz").read_bytes()))
            self.assertEqual(jan["rennen"][0]["p"][0].get("st"), "nichtstarter")


class NieOeffentlich(unittest.TestCase):
    """Der Anbieter will die Daten nicht in einem öffentlichen Projekt, auch nicht verschlüsselt."""
    def test_us_bin_ist_ausgeschlossen(self):
        regeln = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
        self.assertIn("online/inhalt/us.bin", regeln); self.assertIn("us_privat/", regeln)
        self.assertNotIn("us.bin", (ROOT / "scripts" / "wetten.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
