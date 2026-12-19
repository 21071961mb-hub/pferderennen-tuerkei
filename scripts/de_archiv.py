"""Deutschland-Archiv nachholen: gelaufene Rennen von deutscher-galopp.de in de.bin übernehmen.

  SEITEN_CODE=... python scripts/de_archiv.py --bin online/inhalt/de.bin            # Ergebnisse-Seite (ca. 5 Monate)
  SEITEN_CODE=... python scripts/de_archiv.py --bin online/inhalt/de.bin --max 50   # höchstens 50 Rennseiten je Lauf

Quelle: /gr/renntage/ergebnisse/ (frei, robots.txt erlaubt sie; gesperrt sind nur Suchparameter und PDFs).
Langsam: eine Seite alle 3 Sekunden (holen() aus de_aktuell). Kein Login.
Schon vorhandene Ergebnisse werden nie noch einmal geladen. Zwischenstände werden alle 25 Rennen gespeichert,
ein Abbruch verliert also nichts. Vor dem Schreiben wird die Datei neu gelesen und zusammengeführt
(falls der GitHub-Lauf sie inzwischen geändert hat).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import de_aktuell as de  # noqa: E402

ERGEBNISSE = de.BASIS + "/gr/renntage/ergebnisse/"


def zusammenfuehren(basis: dict, neue: dict[str, dict]) -> dict:
    """Neue Archivrennen in den (frisch gelesenen) Stand einfügen; vorhandene Ergebnisse bleiben unangetastet."""
    r = {x["id"]: x for x in basis.get("rennen", [])}
    n = 0
    for rid, x in neue.items():
        if rid in r and r[rid].get("erg"):
            continue
        r[rid] = x
        n += 1
    basis["rennen"] = sorted(r.values(), key=lambda x: (x.get("d", ""), x.get("b", ""), x.get("z") or "", x.get("nr") or 0))
    basis["archiv_nachgeholt"] = basis.get("archiv_nachgeholt", 0) + n
    return basis


def schreiben(pfad: Path, code: str, neue: dict[str, dict]) -> int:
    basis = de.alte_daten(Path("-"), pfad, code)
    vorher = len(basis.get("rennen", []))
    daten = zusammenfuehren(basis, neue)
    pfad.write_bytes(de.verschluesseln(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), code))
    return len(daten["rennen"]) - vorher


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True)
    ap.add_argument("--max", type=int, default=1000)
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    if not code:
        print("Kein SEITEN_CODE – nichts geschrieben.")
        return 1
    pfad = Path(a.bin)
    alt = de.alte_daten(Path("-"), pfad, code)
    if not alt.get("rennen"):
        print("de.bin nicht lesbar – Abbruch, damit nichts überschrieben wird.")
        return 1
    fertig = {r["id"] for r in alt["rennen"] if r.get("erg")}
    tage = [t for t in de.lies_uebersicht(de.holen(ERGEBNISSE)) if t.get("rennen")]
    offen = [(t, i) for t in tage for i in t["rennen"] if "DE-" + i not in fertig]
    print(f"Ergebnisse-Seite: {len(tage)} Renntage ({tage[0]['d'] if tage else '-'} bis {tage[-1]['d'] if tage else '-'}), "
          f"{sum(len(t['rennen']) for t in tage)} Rennen, davon {len(offen)} neu")
    neue: dict[str, dict] = {}
    fehler = 0
    for k, (t, i) in enumerate(offen[:a.max], 1):
        d8 = t["d"].replace("-", "")
        url = f"{de.BASIS}/gr/renntage/rennen.php?id={i}&d={d8}&s=R"
        try:
            html = de.holen(url)
            r = de.lies_rennen(html)
            if not r.get("p") or not r.get("erg"):
                print("  ohne Ergebnis:", url); fehler += 1; continue
            if "quoten" not in r:
                import re
                q = de.quoten(re.sub(r"\s+", " ", de._seitentext(html)))
                if q:
                    r["quoten"] = q
                else:
                    r["ohne_quoten"] = 1
            eintrag = {"nr": t.get("nr", {}).get(i)}
            x = de.einordnen(r, "DE-" + i, url, t["d"], eintrag, t.get("ort"))
            neue[x["id"]] = x
            print(f"  {k}/{len(offen)} {x['d']} {x.get('bahn')} R{x.get('nr')}: {len(x['p'])} Pferde")
        except Exception as e:
            print("  übersprungen:", url, e); fehler += 1
        if k % 25 == 0:
            print("  Zwischenstand gespeichert:", schreiben(pfad, code, neue), "neue Rennen")
    dazu = schreiben(pfad, code, neue)
    print(f"Fertig: {len(neue)} Rennen gelesen, {dazu} neu in {pfad.name}, {fehler} Fehler")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
