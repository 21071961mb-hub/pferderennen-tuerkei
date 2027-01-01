"""Leser für die automatischen Tipps außerhalb der Türkei. Alle Pferdenamen sind erfunden."""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import tipps_aktuell as t  # noqa: E402

H = dt.date(2027, 1, 1)


class Tipps(unittest.TestCase):
    def test_hilfen(self):
        self.assertEqual([t.bahn_kern(x) for x in ("Belmont Park", "Belmont at the Big A", "Sam Houston Race Park", "Fair Grounds Race Course", "The Downs")],
                         ["belmont", "belmont", "sam-houston", "fair-grounds", "the-downs"])
        self.assertEqual(t.datum_en("Thursday, December 31st, 2026"), "2026-12-31")
        self.assertEqual(t.datum_en("https://x/todays-free-horse-picks-friday-january-1st-2027-238760/"), "2027-01-01")
        self.assertEqual((t.naechstes_jahr(12, 31, H), t.naechstes_jahr(1, 2, dt.date(2026, 12, 31))), ("2026-12-31", "2027-01-02"))

    def test_ultimatecapper(self):
        h = "<p>Race 9: 1 Ohne Bahn</p><p><strong>Belmont Park &#8211; 11:40 ET</strong><br />Race 1: 2 Testpferd<br>Race 2: 1A Waya&#8217;s Probe</p><p>Fair Grounds – 1:35 CT<br>Race 1: 6 Muster</p>"
        r = t.uc_beitrag(h, "2027-01-01")
        self.assertEqual([(x["b"], x["nr"], x["p"]) for x in r],
                         [("belmont", 1, [[2, "Testpferd"]]), ("belmont", 2, [["1A", "Waya’s Probe"]]), ("fair-grounds", 1, [[6, "Muster"]])])

    def test_racingdudes(self):
        k = "<tr><th>Race</th><th>Pick</th><th>Odds</th></tr>"
        h = f"<h2>December 31, 2026</h2><table>{k}<tr><td>1</td><td><span>3</span> Alt</td><td>3-1</td></tr></table><h2>January 1, 2027</h2><table>{k}<tr><td>1</td><td><span>4</span> Neu Hier</td><td>2-1</td></tr><tr><td>2</td><td>Premium</td></tr></table>"
        self.assertEqual([(x["d"], x["nr"], x["p"]) for x in t.rd_seite(h, "Gulfstream Park")], [("2026-12-31", 1, [[3, "Alt"]]), ("2027-01-01", 1, [[4, "Neu Hier"]])])

    def test_vsin(self):
        l = "".join(f'<a href="https://vsin.com/horse-racing/{x}/">' for x in ("gulfstream-park-horse-racing-picks-and-predictions-today-for-friday-january-1", "horse-racing-picks-today-at-oaklawn-for-friday-january-1", "horse-racing-picks-today-at-belmont-park-for-thursday-december-31"))
        self.assertEqual([x[1:] for x in t.vsin_links(l, H)], [("2027-01-01", "Gulfstream Park"), ("2027-01-01", "Oaklawn")])
        h = "<p>Mr. Ed</p><p>Race 1 (12:20 p.m. ET) — $27K</p><p>Pair: #4 TESTLING (2-1) with A Jockey and #8 KUBA PROBE’S (5-2).</p><p>$5 DOUBLES OF 4,8/3,6.</p><p>Races 6-9 (2:47 p.m.)</p><p>#9 FALSCH</p><p>R6: 3,6,8</p>"
        self.assertEqual([(x["nr"], x["p"]) for x in t.vsin_beitrag(h, "2027-01-01", "X")], [(1, [[4, "Testling"], [8, "Kuba Probe’s"]]), (6, [[3, ""], [6, ""], [8, ""]])])
        self.assertEqual(t.vsin_beitrag(h.replace("Mr. Ed", "Jemand"), "2027-01-01", "X"), [])

    def test_predictem(self):
        h = "<h3>Gulfstream Park Picks for Friday, January 1st, 2027</h3><p>Race 1</p><p>Eins Test<br>Zwei Test<br>Drei Test</p><p>Eins Test ist schneller geworden und steht deshalb bei uns ganz vorne.</p><p>Kurzer Rest</p><p>Race 2</p><p>Vier</p>"
        self.assertEqual([(x["d"], x["b"], x["nr"], [p[1] for p in x["p"]]) for x in t.pt_seite(h)],
                         [("2027-01-01", "gulfstream", 1, ["Eins Test", "Zwei Test", "Drei Test"]), ("2027-01-01", "gulfstream", 2, ["Vier"])])

    def test_trackside(self):
        h = "<h1>Picks for Saturday, January 2, 2027</h1><p>1 Top pick Vor Dem Rennen X</p><h3>Race 1</h3><p>9 Top pick Testling Zwei Muster M · Probe P</p><p>Why Testling Zwei: schnell</p><h3>Race 2</h3><p>3 Top pick Echt Gut Muster</p><p>Why Echt Gut: ja</p><p>Value play 11 Viel Mehr Bet at 9-2 or higher</p>"
        self.assertEqual([(x["nr"], x["p"]) for x in t.ts_seite(h, "2027-01-02", "Belmont Park")], [(1, [[9, "Testling Zwei"]]), (2, [[3, "Echt Gut"], [11, "Viel Mehr"]])])
        seiten = {"/": '<a href="/belmont-park-picks/2027-01-02/">', "/belmont-park-picks/2027-01-02/": h, "/belmont-park-picks/2027-01-01/": h}
        r = t.tracksideprofits(lambda u: seiten[u.replace("https://picks.tracksideprofits.com", "")], H)
        self.assertEqual({x["d"] for x in r}, {"2027-01-02"})      # Ersatzseite unter falschem Datum zählt nicht

    def test_eponies(self):
        a = "<a href='/racing-picks/picks/?trackCode={}&#038;sdate=2027-01-01&#038;type=2'>x</a>"
        self.assertEqual(t.ep_links("<h2>Premium Nav</h2>" + a.format("FG") + "<h3>Premium Picks</h3>" + a.format("BEL")),
                         [("https://e-ponies.com/racing-picks/picks/?trackCode=FG&sdate=2027-01-01&type=2", "2027-01-01")])
        self.assertEqual(t.ep_links(a.format("FG")), [])           # ohne erkennbare Grenze nichts holen
        pf = "".join(f"<div>{n}</div><div>{x} (JOCKEY) | TRAINER</div><div>7-5 1.4</div><div>66.3</div>" for n, x in ((6, "EINS"), (1, "ZWEI'S TEST"), ("2B", "DREI"), (4, "VIER")))
        r = t.ep_seite(f"<h1>Picks and Stats - FairGrounds - January 1, 2027</h1><div>1st</div><div>Total</div>{pf}")
        self.assertEqual([(x["b"], x["d"], x["nr"], x["p"]) for x in r], [("fair-grounds", "2027-01-01", 1, [[6, "Eins"], [1, "Zwei's Test"], ["2B", "Drei"]])])

    def test_hkdn(self):
        z = "<td><div><span>8</span>.<span>TEST EINS</span></div><div><span>1</span>.<span>B C'S</span></div></td>"
        h = f"<div>2027-01-01 Sha Tin</div><table><tr><th></th><th>R1<br>12:30</th><th>R2 13:00</th></tr><tr><th><b>Max Muster</b><i>Editor</i></th>{z}<td></td></tr><tr><th>MOST FAVOURED</th>{z}<td></td></tr></table>"
        self.assertEqual(t.hkdn_seite(h), [{"l": "hk", "d": "2027-01-01", "b": "sha-tin", "bn": "Sha Tin", "nr": 1, "y": "Max Muster", "q": "hkdnform.com", "p": [[8, "Test Eins"], [1, "B C's"]]}])

    def test_sammeln(self):
        def x(d, n): return t.tipp(d, "Belmont Park", 1, "A", "a", [[n, "N"]])
        def kaputt(l, h): raise RuntimeError("HTTP 403")
        alt = {"tipps": [x("2026-12-31", 1), x("2027-01-01", 1), x("2026-01-01", 1), dict(x("2027-01-01", 7), y="B")]}
        r = t.sammeln(alt, H, lambda: None, {"a": lambda l, h: [x("2026-12-31", 9), x("2027-01-01", 2)], "b": kaputt})
        # Vergangenes bleibt unverändert, Heutiges wird erneuert, zu Altes fällt weg, ausgefallene Quelle behält ihre Tipps
        self.assertEqual([(z["d"], z["y"], z["p"][0][0]) for z in r["tipps"]], [("2026-12-31", "A", 1), ("2027-01-01", "A", 2), ("2027-01-01", "B", 7)])
        self.assertEqual(r["fehler"], 1)


if __name__ == "__main__":
    unittest.main()
