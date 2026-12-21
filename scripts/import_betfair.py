"""Import der kostenlosen Betfair-Startpreise (BSP) als Quoten.

Quelle: https://promo.betfair.com/betfairsp/prices  (eine CSV je Tag, Land und Markt)
Lizenz/Nutzung: frei abrufbar, ohne Login. Daten bleiben im privaten Repo.

Aufruf:
    python scripts/import_betfair.py                      # gestern, alle Länder
    python scripts/import_betfair.py --datum 2026-12-11
    python scripts/import_betfair.py --datei pfad.csv --markt sieg --land GB   # lokale Datei
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import re
import sys
import urllib.error
import urllib.request

from common import lade_aliase, pferd_id, rennbahn_id, rennen_id, schreibe_zeilen, zahl

BASIS_URL = "https://promo.betfair.com/betfairsp/prices/dwbfprices{cc}{markt}{ddmmyyyy}.csv"
# Betfair-Kürzel -> ISO-Ländercode
LAENDER = {"uk": "GB", "ire": "IE", "fra": "FR", "usa": "US", "aus": "AU", "rsa": "ZA"}
MAERKTE = {"win": "sieg", "place": "platz"}


class Gesperrt(Exception):
    """Betfair verweigert den Zugang (z. B. nach Land oder für Rechenzentren)."""


def lade_url(url: str) -> str | None:
    req = urllib.request.Request(url, headers={"User-Agent": "pferderennen-statistik/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode("utf-8-sig", errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None  # an diesem Tag keine Rennen in diesem Land
        if e.code in (401, 403, 451):
            raise Gesperrt(f"HTTP {e.code}")   # Zugang gesperrt ist etwas anderes als „keine Rennen“
        raise


def parse_zeit(text: str) -> tuple[str, str]:
    """'12-12-2026 13:05' oder '12-12-2026 13:05:00' -> ('2026-12-12', '13:05')."""
    text = text.strip()
    for fmt in ("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            t = dt.datetime.strptime(text, fmt)
            return t.strftime("%Y-%m-%d"), t.strftime("%H:%M")
        except ValueError:
            continue
    raise ValueError(f"Unbekanntes Zeitformat: {text!r}")


def bahn_aus_menu(menu_hint: str) -> str:
    """'UK / Kemp 12th Dec' -> 'Kemp'. 'GB / Kemp (GB) 12th Dec' -> 'Kemp (GB)'."""
    teil = menu_hint.split("/", 1)[-1].strip()
    teil = re.sub(r"\s+\d{1,2}(st|nd|rd|th)\s+\w{3}$", "", teil)
    return teil.strip()


def verarbeite(text: str, land: str, markt: str, unbekannt: set[str]) -> list[dict]:
    aliase = lade_aliase()
    reader = csv.DictReader(io.StringIO(text))
    reader.fieldnames = [f.strip().upper() for f in (reader.fieldnames or [])]
    fehlend = {"MENU_HINT", "EVENT_DT", "SELECTION_NAME", "BSP"} - set(reader.fieldnames)
    if fehlend:
        raise ValueError(f"Betfair-Datei hat ein anderes Format, es fehlen Spalten: {sorted(fehlend)}")

    zeilen = []
    for r in reader:
        r = {k: (v or "").strip() for k, v in r.items() if k}
        if not r.get("SELECTION_NAME") or zahl(r.get("BSP")) is None:
            continue
        datum, startzeit = parse_zeit(r["EVENT_DT"])
        bahn_name = bahn_aus_menu(r["MENU_HINT"])
        bahn = rennbahn_id(bahn_name, aliase, unbekannt)
        name = re.sub(r"^\d+\.\s*", "", r["SELECTION_NAME"])
        zeilen.append({
            "rennen_id": rennen_id(land, bahn, datum, startzeit),
            "datum": datum,
            "land": land,
            "rennbahn": bahn,
            "startzeit": startzeit,
            "pferd": pferd_id(name),
            "pferd_name": name,
            "quelle": "betfair",
            "markt": markt,
            "art": "BSP",
            "wert": r["BSP"],
            "wap_vorher": r.get("PPWAP", ""),
            "wap_morgen": r.get("MORNINGWAP", ""),
            "volumen": r.get("PPTRADEDVOL", ""),
            "gewonnen": r.get("WIN_LOSE", ""),
        })
    return zeilen


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--datum", help="YYYY-MM-DD, Standard: gestern")
    p.add_argument("--laender", default=",".join(LAENDER), help="Betfair-Kürzel, z. B. uk,ire,fra")
    p.add_argument("--datei", help="lokale Betfair-CSV statt Download")
    p.add_argument("--markt", choices=["sieg", "platz"], default="sieg", help="nur mit --datei")
    p.add_argument("--land", help="ISO-Code, nur mit --datei")
    a = p.parse_args()

    unbekannt: set[str] = set()
    alle: list[dict] = []
    gesperrt: set[str] = set()
    if a.datei:
        if not a.land:
            p.error("--land ist mit --datei Pflicht")
        with open(a.datei, encoding="utf-8-sig") as f:
            alle += verarbeite(f.read(), a.land.upper(), a.markt, unbekannt)
    else:
        tag = dt.date.fromisoformat(a.datum) if a.datum else dt.date.today() - dt.timedelta(days=1)
        for cc in [c.strip() for c in a.laender.split(",") if c.strip()]:
            for bf_markt, markt in MAERKTE.items():
                url = BASIS_URL.format(cc=cc, markt=bf_markt, ddmmyyyy=tag.strftime("%d%m%Y"))
                try:
                    text = lade_url(url)
                except Gesperrt as e:
                    gesperrt.add(str(e))
                    continue
                if text is None:
                    print(f"  {cc}/{bf_markt}: keine Datei für {tag}")
                    continue
                neu = verarbeite(text, LAENDER[cc], markt, unbekannt)
                print(f"  {cc}/{bf_markt}: {len(neu)} Quoten")
                alle += neu

    if gesperrt:
        print(f"::error::Betfair verweigert den Zugang: {', '.join(sorted(gesperrt))}. Keine Quoten geholt.")
        return 1
    geaendert = schreibe_zeilen("quoten", alle)
    print(f"Betfair: {len(alle)} Quoten gelesen, {geaendert} neu oder geändert.")
    if unbekannt:
        print("Rennbahnen ohne Alias (bitte in stammdaten/rennbahnen/aliase.csv ergänzen):")
        for n in sorted(unbekannt):
            print(f"  - {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
