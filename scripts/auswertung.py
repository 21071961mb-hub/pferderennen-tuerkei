"""Erzeugt die Tabellen unter auswertung/ (Markdown, lesbar in GitHub und Obsidian).

- uebersicht.md      Datenbestand je Land
- favoriten.md       Wie oft gewinnt der Favorit, und lohnt sich 1 EUR darauf? (Betfair-BSP)
- quotenbereiche.md  Trefferquote und Rendite je Quotenbereich
- jockeys.md         Jockey-Rangliste (aus Ergebnissen)
- trainer.md         Trainer-Rangliste (aus Ergebnissen)
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from pathlib import Path

from common import ROOT, SCHEMA, lese_csv, zahl

AUS = ROOT / "auswertung"
BEREICHE = [(1.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 16.0), (16.0, 1e9)]


def alle(tabelle: str) -> list[dict]:
    zeilen = []
    for pfad in sorted((ROOT / "daten").glob(f"*/*/{SCHEMA[tabelle]['datei']}")):
        zeilen += lese_csv(pfad)
    return zeilen


def pct(a: float, b: float) -> str:
    return f"{100 * a / b:.1f} %" if b else "–"


def md_tabelle(kopf: list[str], zeilen: list[list]) -> str:
    out = ["| " + " | ".join(kopf) + " |", "| " + " | ".join("---" for _ in kopf) + " |"]
    out += ["| " + " | ".join(str(x) for x in z) + " |" for z in zeilen]
    return "\n".join(out)


def schreibe(name: str, titel: str, text: str) -> None:
    stand = dt.date.today().isoformat()
    (AUS / name).write_text(f"# {titel}\n\nStand: {stand} (automatisch erzeugt, nicht von Hand ändern)\n\n{text}\n",
                            encoding="utf-8")


def sieg_quoten() -> dict[str, list[dict]]:
    """rennen_id -> Betfair-Siegquoten aller Starter."""
    rennen = defaultdict(list)
    for q in alle("quoten"):
        if q["quelle"] == "betfair" and q["markt"] == "sieg" and zahl(q["wert"]):
            rennen[q["rennen_id"]].append(q)
    return rennen


def uebersicht(quoten: dict, rennen: list, ergebnisse: list) -> None:
    je_land = defaultdict(lambda: [set(), 0, set(), 0])
    for rid, qs in quoten.items():
        je_land[rid.split("-")[0]][0].add(rid)
        je_land[rid.split("-")[0]][1] += len(qs)
    for r in rennen:
        je_land[r["land"]][2].add(r["rennen_id"])
    for e in ergebnisse:
        je_land[e["rennen_id"].split("-")[0]][3] += 1
    zeilen = [[l, len(v[0]), v[1], len(v[2]), v[3]] for l, v in sorted(je_land.items())]
    schreibe("uebersicht.md", "Datenbestand je Land",
             md_tabelle(["Land", "Rennen mit Quoten", "Quoten", "Rennen mit Ergebnis", "Ergebnisse"], zeilen))


def favoriten(quoten: dict) -> None:
    je_land = defaultdict(lambda: [0, 0, 0.0])
    for rid, qs in quoten.items():
        if not any(q["gewonnen"] == "1" for q in qs):
            continue  # Rennen ohne Sieger (abgesagt o. ä.)
        fav = min(qs, key=lambda q: zahl(q["wert"]))
        land = rid.split("-")[0]
        je_land[land][0] += 1
        if fav["gewonnen"] == "1":
            je_land[land][1] += 1
            je_land[land][2] += zahl(fav["wert"]) - 1
        else:
            je_land[land][2] -= 1
    zeilen = [[l, n, s, pct(s, n), f"{g:+.2f} EUR", pct(g, n)] for l, (n, s, g) in sorted(je_land.items())]
    schreibe("favoriten.md", "Favoriten: Siegquote und Rendite (1 EUR auf den BSP-Favoriten)",
             md_tabelle(["Land", "Rennen", "Favorit gewinnt", "Siegquote", "Gewinn/Verlust", "Rendite"], zeilen)
             + "\n\nRendite ohne Betfair-Kommission (meist 2–5 % auf Gewinne).")


def quotenbereiche(quoten: dict) -> None:
    stat = defaultdict(lambda: [0, 0, 0.0])
    for qs in quoten.values():
        for q in qs:
            w = zahl(q["wert"])
            for lo, hi in BEREICHE:
                if lo <= w < hi:
                    b = stat[(lo, hi)]
                    b[0] += 1
                    if q["gewonnen"] == "1":
                        b[1] += 1
                        b[2] += w - 1
                    else:
                        b[2] -= 1
    zeilen = []
    for lo, hi in BEREICHE:
        n, s, g = stat[(lo, hi)]
        name = f"{lo:g} bis {hi:g}" if hi < 1e9 else f"ab {lo:g}"
        zeilen.append([name, n, s, pct(s, n), pct(g, n)])
    schreibe("quotenbereiche.md", "Trefferquote und Rendite je Quotenbereich (Betfair-BSP, alle Länder)",
             md_tabelle(["BSP-Bereich", "Starter", "Sieger", "Siegquote", "Rendite"], zeilen))


def rangliste(feld: str, datei: str, titel: str, starter: list, ergebnisse: list, quoten: dict,
              min_ritte: int = 10) -> None:
    erg = {(e["rennen_id"], e["pferd"]): e for e in ergebnisse}
    bsp = {(q["rennen_id"], q["pferd"]): zahl(q["wert"]) for qs in quoten.values() for q in qs}
    stat = defaultdict(lambda: [0, 0, 0, 0.0, 0])
    for s in starter:
        e = erg.get((s["rennen_id"], s["pferd"]))
        if not s.get(feld) or not e or e["status"] == "nichtstarter":
            continue
        st = stat[s[feld]]
        st[0] += 1
        sieg = e["platz"] == "1"
        st[1] += sieg
        st[2] += e["platz"] in ("1", "2", "3")
        quote = bsp.get((s["rennen_id"], s["pferd"])) or zahl(e["sp_dezimal"])
        if quote:
            st[4] += 1
            st[3] += (quote - 1) if sieg else -1
    zeilen = sorted(([n, a, s, pct(s, a), pct(p, a), pct(g, mit) if mit else "–"]
                     for n, (a, s, p, g, mit) in stat.items() if a >= min_ritte),
                    key=lambda z: (-z[2], -z[1]))[:50]
    schreibe(datei, titel, md_tabelle(["Name", "Ritte", "Siege", "Siegquote", "Platzquote (1–3)", "Rendite"], zeilen)
             + f"\n\nNur Namen mit mindestens {min_ritte} Starts. Rendite mit Betfair-BSP, sonst Startpreis.")


def main() -> None:
    AUS.mkdir(exist_ok=True)
    quoten = sieg_quoten()
    rennen, starter, ergebnisse = alle("rennen"), alle("starter"), alle("ergebnisse")
    uebersicht(quoten, rennen, ergebnisse)
    favoriten(quoten)
    quotenbereiche(quoten)
    rangliste("jockey", "jockeys.md", "Jockey-Rangliste", starter, ergebnisse, quoten)
    rangliste("trainer", "trainer.md", "Trainer-Rangliste", starter, ergebnisse, quoten)
    print(f"Auswertung: {len(quoten)} Rennen mit Quoten, {len(ergebnisse)} Ergebnisse verarbeitet.")


if __name__ == "__main__":
    main()
