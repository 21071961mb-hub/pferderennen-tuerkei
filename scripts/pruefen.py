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


def doppelte_jockeys(rennen: dict[str, list[str]]) -> list[str]:
    """Ein Jockey kann in einem Rennen nur ein Pferd reiten. {rennen_id: [jockey, ...]} -> Warnungen."""
    w = []
    for rid, js in sorted(rennen.items()):
        doppelt = sorted({j for j in js if j and js.count(j) > 1})
        if doppelt:
            w.append(f"{rid}: Jockey mehrfach im selben Rennen: {', '.join(doppelt)} (Namen verwechselt?)")
    return w


def warnungen() -> list[str]:
    import json
    from collections import defaultdict
    rennen: dict[str, list[str]] = defaultdict(list)
    for pfad in sorted((ROOT / "daten").glob("*/*/starter.csv")):
        for z in lese_csv(pfad):
            rennen[z.get("rennen_id", "")].append((z.get("jockey") or "").strip().upper())
    tr = ROOT / "daten" / "TR_AKTUELL" / "aktuell.json"
    if tr.exists():
        try:
            for r in json.loads(tr.read_text(encoding="utf-8")).get("rennen", []):
                rennen["yb:" + r.get("id", "")] = [p.get("j") or "" for p in r.get("p", []) if p.get("st") != "nichtstarter"]
        except ValueError:
            pass
    # TJK kürzt manchmal mehrdeutig ("S.ÇELİK" für Salih und Serhat Çelik). Hat yenibeygir dasselbe Rennen
    # ohne Doppelung, löst die Seite das auf (voller Name) -> keine Warnung für das TJK-Rennen.
    for rid in [k for k in rennen if not k.startswith("yb:")]:
        y = rennen.get("yb:" + rid)
        if y and len(set(filter(None, y))) == len(list(filter(None, y))):
            del rennen[rid]
    return doppelte_jockeys(rennen)


def main() -> int:
    for w in warnungen()[:50]:
        print("WARNUNG", w)
    fehler = pruefe()
    for f in fehler[:200]:
        print("FEHLER", f)
    if len(fehler) > 200:
        print(f"... und {len(fehler) - 200} weitere")
    print("Prüfung:", "OK" if not fehler else f"{len(fehler)} Fehler")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
