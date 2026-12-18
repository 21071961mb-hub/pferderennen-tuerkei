"""Prüft alle CSV-Dateien unter daten/ gegen schema/tabellen.json.

Meldet: falsche Spalten, leere Pflichtfelder, doppelte Schlüssel, ungültige
Werte und kaputte Zahlen. Exit-Code 1 bei Fehlern (damit GitHub den Pull
Request rot markiert).
"""
from __future__ import annotations

import sys

from common import ROOT, SCHEMA, lese_csv, zahl

ZAHLEN = {"distanz_m", "gewicht_kg", "wert", "wap_vorher", "wap_morgen", "volumen", "zeit_s", "sp_dezimal"}
WERTE = SCHEMA["_werte"]


def pruefe() -> list[str]:
    fehler: list[str] = []
    for tabelle, spec in SCHEMA.items():
        if tabelle.startswith("_"):
            continue
        for pfad in sorted((ROOT / "daten").glob(f"*/*/{spec['datei']}")):
            rel = pfad.relative_to(ROOT)
            kopf = pfad.read_text(encoding="utf-8").splitlines()[0].split(",") if pfad.stat().st_size else []
            if kopf != spec["spalten"]:
                fehler.append(f"{rel}: Spalten passen nicht zum Schema")
                continue
            gesehen = set()
            for nr, z in enumerate(lese_csv(pfad), start=2):
                for feld in spec["pflicht"]:
                    if not z.get(feld):
                        fehler.append(f"{rel}:{nr}: Pflichtfeld '{feld}' ist leer")
                for feld, erlaubt in WERTE.items():
                    if z.get(feld) and z[feld] not in erlaubt:
                        fehler.append(f"{rel}:{nr}: '{feld}' = '{z[feld]}' ist nicht erlaubt {erlaubt}")
                for feld in ZAHLEN & z.keys():
                    if z[feld] and zahl(z[feld]) is None:
                        fehler.append(f"{rel}:{nr}: '{feld}' = '{z[feld]}' ist keine Zahl")
                k = tuple(z.get(f, "") for f in spec["schluessel"])
                if k in gesehen:
                    fehler.append(f"{rel}:{nr}: doppelter Eintrag {k}")
                gesehen.add(k)
                land = pfad.parent.parent.name
                if not z.get("rennen_id", "").startswith(land + "-"):
                    fehler.append(f"{rel}:{nr}: rennen_id gehört nicht zum Ordner {land}")
    return fehler


def main() -> int:
    fehler = pruefe()
    for f in fehler[:200]:
        print("FEHLER", f)
    if len(fehler) > 200:
        print(f"... und {len(fehler) - 200} weitere")
    print("Prüfung:", "OK" if not fehler else f"{len(fehler)} Fehler")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
