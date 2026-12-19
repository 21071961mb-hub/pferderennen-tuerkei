import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import yorum_aktuell as y  # noqa: E402


class YorumTest(unittest.TestCase):
    def test_rubrikname_tuerkisch(self):
        self.assertEqual(y.ist_rubrik_name("ATLARIN DİLİNDEN ALTILI GANYAN TAHMİNİ"), "Atların Dilinden")
        self.assertEqual(y.ist_rubrik_name("KURNAZ ABİ'NİN ALTILI GANYAN TAHMİNİ"), "Kurnaz Abi")
        self.assertEqual(y.ist_rubrik_name("GAZETE BÜLTEN ORTALAMASI"), "Gazete bülten ortalaması")

    def test_tipp_banko_nur_aus_pferden(self):
        t = y.tipp("2026-12-19", "istanbul", 3, "X", "q", [8, 2], banko=[8, 5])
        self.assertEqual(t["banko"], [8])
        self.assertIsNone(y.tipp("2026-12-19", "istanbul", 3, "X", "q", []))

    def test_bilanz_und_masse(self):
        kup = [{"u": "a", "start": 1, "legs": [[1, 2], [3]]}, {"u": "b", "start": 1, "legs": [[2], [4, 5]]}]
        sieg = {("d", "x", 1): 2, ("d", "x", 2): 3}
        feld = {("d", "x", 1): 8, ("d", "x", 2): 8}
        bil = {}
        self.assertEqual(y.bilanz_buchen(bil, kup, "d", "x", sieg, feld), 3)
        self.assertEqual(bil["a"]["t"], 1)
        self.assertEqual(bil["b"]["h"], 1)
        m = y.masse(kup, "d", "x", bil)
        self.assertEqual(m["1"]["n"], 2)
        self.assertEqual(m["1"]["c"]["2"], 2)

    def test_ganyantime(self):
        import datetime as dt
        self.assertEqual(y.gt_url(dt.date(2026, 12, 9), "istanbul"),
                         "https://www.ganyantime2.com/2026/12/9-aralik-istanbul-yazar-tahminleri.html")
        html = (Path(__file__).resolve().parent / "fixtures" / "gt" / "istanbul.html").read_text(encoding="utf-8")
        ts = y.gt_kupons(html, "2026-12-19", "istanbul")
        self.assertEqual(len({t["y"] for t in ts}), 4)                      # 4 Autoren
        self.assertEqual(len(ts), 48)                                      # je 2 Altılı × 6 Koşu
        iu = {t["nr"]: t for t in ts if t["y"] == "GanyanTime · İ.U"}
        self.assertEqual(iu[1]["p"], [7, 2, 3, 6, 4, 1, 5])
        self.assertEqual((iu[6]["p"], iu[6]["banko"]), ([2], [2]))
        self.assertEqual(iu[8]["p"], [8, 13])
        self.assertEqual(y.gt_kupons("<html>kaputt</html>", "2026-12-19", "istanbul"), [])


if __name__ == "__main__":
    unittest.main()
