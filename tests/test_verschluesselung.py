"""Verschlüsselung: ein Salt für alle Dateien, alte Dateien bleiben lesbar, falscher Code löscht nie Daten."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
try:
    import cryptography  # noqa: F401
    import de_aktuell as de
    HAT = True
except ImportError:
    HAT = False


@unittest.skipUnless(HAT, "cryptography fehlt")
class Verschluesselung(unittest.TestCase):
    def test_hin_und_zurueck(self):
        a, b = de.verschluesseln("Çim ğüş", "test-code"), de.verschluesseln("Çim ğüş", "test-code")
        self.assertEqual(de.entschluesseln(a, "test-code"), "Çim ğüş")
        self.assertEqual(a[3:19], b[3:19])          # gleicher Salt -> der Browser rechnet den Schlüssel nur einmal
        self.assertNotEqual(a[19:31], b[19:31])     # aber nie zweimal derselbe IV

    def test_falscher_code_bricht_ab(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.bin"
            f.write_bytes(de.verschluesseln('{"rennen": [1]}', "richtig"))
            self.assertEqual(de.alte_daten(Path("-"), f, "richtig"), {"rennen": [1]})
            with self.assertRaises(SystemExit):
                de.alte_daten(Path("-"), f, "falsch")
            self.assertEqual(de.alte_daten(Path(d) / "fehlt.json", Path(d) / "fehlt.bin", "x"), {"rennen": []})


if __name__ == "__main__":
    unittest.main()
