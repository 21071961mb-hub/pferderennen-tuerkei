"""Personen-Schlüssel: verschiedene Jockeys mit gleichem Nachnamen dürfen nie zusammenfallen,
und ein Jockey darf in einem Rennen nicht bei zwei Pferden stehen (erfundene Namen)."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pruefen  # noqa: E402
import seite_bauen  # noqa: E402


def js_funktion(src: str, name: str) -> str:
    """Quelltext einer Funktion aus app.js herausschneiden (bis zur schließenden Klammer auf Einrückung 2)."""
    i = src.index("  function " + name + "(")
    j = src.index("\n  }\n", i)
    return src[i:j + 4]


class Schluessel(unittest.TestCase):
    def test_tjk_kuerzel_bleibt_vollstaendig(self):
        self.assertEqual(seite_bauen.person_key("M.S.KORKMAZ"), "M.S.KORKMAZ")
        self.assertEqual(seite_bauen.person_key("MÜS.KORKMAZ"), "MÜS.KORKMAZ")
        self.assertNotEqual(seite_bauen.person_key("M.S.KORKMAZ"), seite_bauen.person_key("M.KORKMAZ"))

    def test_doppelter_jockey_wird_gemeldet(self):
        w = pruefen.doppelte_jockeys({"TR-x-1": ["A.KORKMAZ", "B.YILMAZ", "A.KORKMAZ"], "TR-x-2": ["A.KORKMAZ", "B.YILMAZ"]})
        self.assertEqual(len(w), 1)
        self.assertIn("A.KORKMAZ", w[0])


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class ZuordnungImBrowser(unittest.TestCase):
    def lauf(self, keys):
        src = (ROOT / "seite" / "app.js").read_text(encoding="utf-8")
        code = js_funktion(src, "personTeile") + js_funktion(src, "personPasst") + js_funktion(src, "personZuordnung")
        code += "\nconsole.log(JSON.stringify(personZuordnung(" + json.dumps(keys, ensure_ascii=False) + ")));"
        out = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout
        return json.loads(out)

    def test_eindeutig_wird_zusammengefuehrt(self):
        m = self.lauf(["M.S.KORKMAZ", "MEHMET SAİT KORKMAZ", "ER.TANRIVER", "E.TANRIVER"])
        self.assertEqual(m.get("M.S.KORKMAZ"), "MEHMET SAİT KORKMAZ")
        self.assertEqual(m.get("E.TANRIVER"), "ER.TANRIVER")

    def test_mehrdeutig_bleibt_getrennt(self):
        # M.KORKMAZ könnte Mehmet oder Müslüm sein -> keine Zuordnung; Mehmet Sait hat zwei Vornamen -> passt nicht
        m = self.lauf(["M.KORKMAZ", "MEHMET KORKMAZ", "MÜSLÜM KORKMAZ", "MEHMET SAİT KORKMAZ"])
        self.assertNotIn("M.KORKMAZ", m)
        self.assertEqual(len(set(["MEHMET KORKMAZ", "MÜSLÜM KORKMAZ", "MEHMET SAİT KORKMAZ"]) - set(m)), 3)

    def test_kurz_passt_genau_einmal(self):
        m = self.lauf(["MÜS.KORKMAZ", "MÜSLÜM KORKMAZ", "MEHMET KORKMAZ"])
        self.assertEqual(m.get("MÜS.KORKMAZ"), "MÜSLÜM KORKMAZ")

    def test_klammerzusatz_ist_kein_vorname(self):
        # yenibeygir schreibt manche Jockeys mit Zusatz in Klammern; TJK kürzt auf "O.YILDIZ"
        m = self.lauf(["O.YILDIZ", "ONUR (FİLİTOĞLU) YILDIZ", "ALİ YILDIZ", "TOLGA YILDIZ"])
        self.assertEqual(m.get("O.YILDIZ"), "ONUR (FİLİTOĞLU) YILDIZ")
        self.assertNotIn("ONUR (FİLİTOĞLU) YILDIZ", m)

    def test_klammer_macht_nichts_mehrdeutig_eindeutig(self):
        m = self.lauf(["O.YILDIZ", "ONUR (FİLİTOĞLU) YILDIZ", "OĞUZ YILDIZ"])
        self.assertNotIn("O.YILDIZ", m)


if __name__ == "__main__":
    unittest.main()
