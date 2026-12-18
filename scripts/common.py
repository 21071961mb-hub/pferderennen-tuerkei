"""Gemeinsame Hilfsfunktionen: IDs, Pfade, CSV lesen/schreiben, Rennbahn-Aliase."""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema" / "tabellen.json").read_text(encoding="utf-8"))
ALIAS_DATEI = ROOT / "stammdaten" / "rennbahnen" / "aliase.csv"


def slug(text: str) -> str:
    """'Baden-Baden (GER)' -> 'baden-baden-ger'. Umlaute werden zu ae/oe/ue."""
    text = (text or "").strip().lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def pferd_id(name: str) -> str:
    """Pferde-ID aus dem Namen, ohne Länderzusatz wie '(IRE)'.
    Betfair lässt den Zusatz meist weg, rpscrape nicht; ohne ihn passen beide
    Quellen zusammen. Gleichnamige Pferde verschiedener Jahrgänge bekommen in
    stammdaten/pferde/ später eine eigene Notiz mit Geburtsjahr."""
    return slug(re.sub(r"\s*\([A-Z]{2,3}\)\s*$", "", (name or "").strip()))


def rennen_id(land: str, rennbahn: str, datum: str, startzeit: str) -> str:
    return f"{land.upper()}-{rennbahn}-{datum.replace('-', '')}-{startzeit.replace(':', '')}"


def lade_aliase() -> dict[str, str]:
    """alias (klein) -> rennbahn_id. Unbekannte Namen werden einfach geslugt."""
    aliase: dict[str, str] = {}
    if ALIAS_DATEI.exists():
        with ALIAS_DATEI.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                aliase[row["alias"].strip().lower()] = row["rennbahn_id"].strip()
    return aliase


def rennbahn_id(name: str, aliase: dict[str, str], unbekannt: set[str] | None = None) -> str:
    key = re.sub(r"\s*\((?:aw|gb|ire|fr|fra|usa|aus|rsa|ger)\)\s*", " ", name.strip().lower()).strip()
    if key in aliase:
        return aliase[key]
    if unbekannt is not None:
        unbekannt.add(name.strip())
    return slug(key)


def tabellen_pfad(tabelle: str, land: str, jahr: str) -> Path:
    return ROOT / "daten" / land.upper() / jahr / SCHEMA[tabelle]["datei"]


def lese_csv(pfad: Path) -> list[dict[str, str]]:
    if not pfad.exists():
        return []
    with pfad.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def schreibe_zeilen(tabelle: str, zeilen: list[dict[str, str]]) -> int:
    """Fügt Zeilen in die passenden Land/Jahr-Dateien ein.
    Gleicher Schlüssel = Zeile wird ersetzt, damit Wiederholungen nichts doppeln.
    Gibt die Anzahl neuer oder geänderter Zeilen zurück."""
    spec = SCHEMA[tabelle]
    gruppen: dict[tuple[str, str], list[dict[str, str]]] = {}
    for z in zeilen:
        land, jahr = z["rennen_id"].split("-")[0], _jahr_aus_id(z["rennen_id"])
        gruppen.setdefault((land, jahr), []).append(z)

    geaendert = 0
    for (land, jahr), neu in gruppen.items():
        pfad = tabellen_pfad(tabelle, land, jahr)
        bestand = {_key(z, spec["schluessel"]): z for z in lese_csv(pfad)}
        for z in neu:
            z = {s: ("" if z.get(s) is None else str(z.get(s))) for s in spec["spalten"]}
            k = _key(z, spec["schluessel"])
            if bestand.get(k) != z:
                geaendert += 1
            bestand[k] = z
        pfad.parent.mkdir(parents=True, exist_ok=True)
        with pfad.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=spec["spalten"])
            w.writeheader()
            for k in sorted(bestand):
                w.writerow(bestand[k])
    return geaendert


def _key(z: dict[str, str], felder: list[str]) -> tuple[str, ...]:
    return tuple(z.get(f, "") for f in felder)


def _jahr_aus_id(rid: str) -> str:
    m = re.search(r"-(\d{4})\d{4}-\d{4}$", rid)
    if not m:
        raise ValueError(f"Ungültige rennen_id: {rid}")
    return m.group(1)


def zahl(text: str | None) -> float | None:
    try:
        return float(str(text).replace(",", "."))
    except (TypeError, ValueError):
        return None
