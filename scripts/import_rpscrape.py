"""Import von Ergebnissen aus rpscrape-CSV-Dateien.

rpscrape (https://github.com/joenano/rpscrape) lädt Ergebnisse für GB, IRE, FR,
ITY u. a. als CSV. Dieses Skript übersetzt sie in unsere Tabellen
rennen, starter und ergebnisse. Spalten werden über ihre Namen gelesen; fehlt
eine optionale Spalte, bleibt das Feld leer.

Aufruf:
    python scripts/import_rpscrape.py pfad/zu/ergebnissen.csv [weitere.csv ...]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys

from common import lade_aliase, pferd_id, rennbahn_id, rennen_id, schreibe_zeilen, zahl

REGION = {"GB": "GB", "IRE": "IE", "FR": "FR", "ITY": "IT", "SWI": "CH", "TUR": "TR",
          "MAL": "MY", "MAC": "MO", "GUE": "GG", "USA": "US", "AUS": "AU", "GER": "DE",
          "UAE": "AE", "HK": "HK", "JPN": "JP", "SAF": "ZA"}
STATUS = {"PU": "nicht_beendet", "F": "nicht_beendet", "UR": "nicht_beendet", "BD": "nicht_beendet",
          "RO": "nicht_beendet", "SU": "nicht_beendet", "REF": "nicht_beendet", "RR": "nicht_beendet",
          "DSQ": "disqualifiziert", "VOI": "nichtstarter", "NR": "nichtstarter"}


def datum_iso(text: str) -> str:
    return text.strip().replace("/", "-")[:10]


def startzeit_24h(text: str) -> str:
    """rpscrape gibt '1:15' statt '13:15' aus. Rennen vor 10 Uhr sind selten,
    daher: Stunde 1-9 -> +12. Echte Morgenrennen (z. B. in Asien) bitte prüfen."""
    m = re.match(r"^(\d{1,2}):(\d{2})", text.strip())
    if not m:
        raise ValueError(f"Unbekannte Startzeit: {text!r}")
    h, mi = int(m.group(1)), m.group(2)
    if 1 <= h <= 9:
        h += 12
    return f"{h:02d}:{mi}"


def kg(lbs: str) -> str:
    v = zahl(lbs)
    return f"{v * 0.45359237:.1f}" if v is not None else ""


def verarbeite(pfad: str, unbekannt: set[str]) -> tuple[list, list, list]:
    aliase = lade_aliase()
    rennen, starter, ergebnisse = {}, [], []
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            if not r.get("horse") or not r.get("course"):
                continue
            land = REGION.get(r.get("region", "").upper(), r.get("region", "").upper()[:2] or "XX")
            datum = datum_iso(r["date"])
            zeit = startzeit_24h(r["off"])
            bahn = rennbahn_id(r["course"], aliase, unbekannt)
            rid = rennen_id(land, bahn, datum, zeit)
            pid = pferd_id(r["horse"])
            rennen[rid] = {
                "rennen_id": rid, "datum": datum, "land": land, "rennbahn": bahn,
                "rennbahn_name": r["course"], "startzeit": zeit, "name": r.get("race_name", ""),
                "kategorie": r.get("pattern") or r.get("class", ""),
                "disziplin": r.get("type", ""), "distanz_m": r.get("dist_m", ""),
                "boden": r.get("going", ""), "preisgeld": r.get("prize", ""),
                "waehrung": "", "starter": r.get("ran", ""), "quelle": "rpscrape",
            }
            starter.append({
                "rennen_id": rid, "pferd": pid, "pferd_name": r["horse"],
                "startnr": r.get("num", ""), "box": r.get("draw", ""), "alter": r.get("age", ""),
                "geschlecht": r.get("sex", ""), "gewicht_kg": kg(r.get("lbs", "")),
                "jockey": r.get("jockey", ""), "trainer": r.get("trainer", ""),
                "besitzer": r.get("owner", ""), "vater": r.get("sire", ""), "mutter": r.get("dam", ""),
                "muttervater": r.get("damsire", ""), "rating": r.get("or", ""), "quelle": "rpscrape",
            })
            pos = r.get("pos", "").upper()
            ergebnisse.append({
                "rennen_id": rid, "pferd": pid,
                "platz": pos if pos.isdigit() else "",
                "status": "beendet" if pos.isdigit() else STATUS.get(pos, "nicht_beendet"),
                "abstand_laengen": r.get("ovr_btn", ""), "zeit_s": r.get("secs", ""),
                "sp_dezimal": r.get("dec", ""), "quelle": "rpscrape",
            })
    return list(rennen.values()), starter, ergebnisse


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dateien", nargs="+")
    a = p.parse_args()
    unbekannt: set[str] = set()
    summe = [0, 0, 0]
    for pfad in a.dateien:
        r, s, e = verarbeite(pfad, unbekannt)
        summe[0] += schreibe_zeilen("rennen", r)
        summe[1] += schreibe_zeilen("starter", s)
        summe[2] += schreibe_zeilen("ergebnisse", e)
    print(f"rpscrape: {summe[0]} Rennen, {summe[1]} Starter, {summe[2]} Ergebnisse neu oder geändert.")
    if unbekannt:
        print("Rennbahnen ohne Alias (bitte in stammdaten/rennbahnen/aliase.csv ergänzen):")
        for n in sorted(unbekannt):
            print(f"  - {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
