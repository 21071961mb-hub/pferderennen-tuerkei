"""Importiert TJK-Dateien aus eingang/tuerkei/ in die Tabellen unter daten/TR/.

Wichtig: tjk.org verbietet automatische Abrufe (robots.txt). Dieses Skript lädt deshalb NICHTS
aus dem Internet. Es liest nur Dateien, die du selbst bei TJK heruntergeladen hast:

  - Tagesprogramm als CSV:   z. B. 05.12.2026-İstanbul-GunlukYarisProgrami-TR.csv
  - Ergebnisse als PDF:      z. B. 05.12.2026-İstanbul-GunlukYarisSonuclari-TR.pdf

Fertige Dateien wandern nach eingang/tuerkei/erledigt/.

  python scripts/import_tjk.py              # alles aus eingang/tuerkei
  python scripts/import_tjk.py --behalten   # Dateien nicht verschieben (zum Testen)
  python scripts/import_tjk.py --ordner pfad/zu/dateien
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

from common import ROOT, SCHEMA, lese_csv, pferd_id, rennen_id, schreibe_zeilen, slug, tabellen_pfad

EINGANG = ROOT / "eingang" / "tuerkei"
AUSRUESTUNG = {"KG", "K", "DB", "SK", "SKG", "GKR", "YP", "ÖG", "DS", "BB", "KT", "TB"}
LAENGEN = {"burun": 0.05, "kısa baş": 0.1, "kisa bas": 0.1, "baş": 0.2, "boyun": 0.3, "yarım boy": 0.5,
           "uzak": 20.0, "ara": 20.0}
NICHT_GESTARTET = {"koşmaz", "kosmaz"}


def bahn_id(name: str) -> str:
    return slug(name.replace("İ", "I").replace("ı", "i"))


def _f(text) -> str:
    t = str(text or "").strip().replace(",", ".")
    try:
        float(t)
        return t
    except ValueError:
        return ""


# ---------------------------------------------------------------- Programm (CSV)
def lies_programm_csv(pfad: Path):
    with pfad.open(encoding="utf-8-sig", errors="replace") as f:
        zeilen = list(csv.reader(f, delimiter=";"))
    kopf = zeilen[0]
    bahn = kopf[0].strip()
    datum = dt.datetime.strptime(kopf[2].strip(), "%d/%m/%Y").date().isoformat()
    rennen, akt, spalten, preis_folgt = [], None, None, False
    for z in zeilen[1:]:
        if not z or not z[0].strip():
            continue
        m = re.match(r"(\d+)\. Kosu :\s*([\d.]+)", z[0])
        if m:
            akt = {"nr": int(m.group(1)), "zeit": m.group(2).replace(".", ":").zfill(5), "kategorie": z[1].strip(),
                   "gruppe": z[2].strip(), "distanz": int(re.sub(r"\D", "", z[4]) or 0), "boden": z[5].strip(),
                   "pferde": [], "preis": ""}
            rennen.append(akt)
            continue
        if z[0].startswith("İkramiye"):
            preis_folgt = True
            continue
        if preis_folgt and akt is not None:
            mp = re.match(r"1\.\)([\d.]+)", z[0])
            akt["preis"] = mp.group(1).replace(".", "") if mp else ""
            preis_folgt = False
            continue
        if z[0] == "At No":
            spalten = z
            continue
        if akt is not None and spalten and z[0].strip().isdigit():
            w = dict(zip(spalten, z))
            teile = w.get("At İsmi", "").split()
            ausr = []
            while teile and teile[-1] in AUSRUESTUNG:
                ausr.insert(0, teile.pop())
            st = w.get("St", "")
            agf = re.findall(r"%([\d.]+)\((\d+)\)", w.get("AGF", ""))
            yas = w.get("Yaş", "").split()
            akt["pferde"].append({
                "nr": z[0].strip(), "pferd": " ".join(teile), "ausruestung": " ".join(ausr),
                "alter": re.sub(r"\D", "", yas[0]) if yas else "", "geschlecht": yas[-1] if len(yas) > 2 else "",
                "vater": w.get("Orijin(Baba)", "").strip(), "mutter": w.get("Orijin(Anne)", "").strip(),
                "gewicht": _f(w.get("Kilo")), "jockey": re.sub(r"\s+AP$", "", w.get("Jokey Adı", "").strip()),
                "besitzer": w.get("Sahip Adı", "").strip(), "trainer": w.get("Antrenör Adı", "").strip(),
                "box": (re.match(r"\d+", st).group(0) if re.match(r"\d+", st) else ""), "ds": "1" if "DS" in st else "",
                "agf": agf[0][0] if agf else "", "agf_rang": agf[0][1] if agf else "",
                "hp": _f(w.get("H")), "form": w.get("Son 6 Yarış", "").strip(), "kgs": w.get("KGS", "").strip(),
                "s20": w.get("s20", "").strip(), "beste_zeit": w.get("EnİyiDerece", "").strip(),
            })
    return bahn, datum, rennen


def programm_importieren(pfad: Path) -> str:
    bahn, datum, rennen = lies_programm_csv(pfad)
    bid, q = bahn_id(bahn), "TJK-Programm"
    r_z, s_z, p_z = [], [], []
    for r in rennen:
        rid = rennen_id("TR", bid, datum, r["zeit"])
        r_z.append({"rennen_id": rid, "datum": datum, "land": "TR", "rennbahn": bid, "rennbahn_name": bahn,
                    "startzeit": r["zeit"], "name": f"{r['nr']}. Koşu", "kategorie": f"{r['kategorie']}, {r['gruppe']}",
                    "disziplin": "Galopp", "distanz_m": r["distanz"], "boden": r["boden"], "preisgeld": r["preis"],
                    "waehrung": "TRY", "starter": len(r["pferde"]), "quelle": q})
        for p in r["pferde"]:
            pid = pferd_id(p["pferd"])
            s_z.append({"rennen_id": rid, "pferd": pid, "pferd_name": p["pferd"], "startnr": p["nr"], "box": p["box"],
                        "alter": p["alter"], "geschlecht": p["geschlecht"], "gewicht_kg": p["gewicht"],
                        "jockey": p["jockey"], "trainer": p["trainer"], "besitzer": p["besitzer"], "vater": p["vater"],
                        "mutter": p["mutter"], "rating": p["hp"], "quelle": q})
            p_z.append({"rennen_id": rid, "pferd": pid, "startnr": p["nr"], "ausruestung": p["ausruestung"],
                        "hp": p["hp"], "agf": p["agf"], "agf_rang": p["agf_rang"], "form6": p["form"], "kgs": p["kgs"],
                        "s20": p["s20"], "beste_zeit": p["beste_zeit"], "tercihli_start": p["ds"], "quelle": q})
    zusammenfuehren("rennen", r_z)
    zusammenfuehren("starter", s_z)
    schreibe_zeilen("tjk_programm", p_z)
    return f"Programm {datum} {bahn}: {len(rennen)} Rennen, {len(s_z)} Pferde"


# ---------------------------------------------------------------- Ergebnisse (PDF)
def laengen(text: str) -> float | None:
    t = (text or "").strip().lower()
    if not t:
        return None
    if t in LAENGEN:
        return LAENGEN[t]
    m = re.match(r"^(\d+(?:,\d+)?)\s*boy", t)
    if m:
        return float(m.group(1).replace(",", "."))
    return None


def ergebnis_importieren(pfad: Path) -> str:
    from tjk_pdf import lies_ergebnis_pdf

    d = lies_ergebnis_pdf(str(pfad))
    if not d["datum"] or not d["bahn"]:
        raise ValueError(f"{pfad.name}: Datum oder Bahn nicht erkannt")
    datum = dt.datetime.strptime(d["datum"], "%d.%m.%Y").date().isoformat()
    bahn, q = d["bahn"], "TJK-Ergebnis"
    bid = bahn_id(bahn)
    r_z, s_z, e_z = [], [], []
    for r in d["rennen"]:
        rid = rennen_id("TR", bid, datum, r["zeit"].zfill(5))
        gelaufen = [p for p in r["pferde"] if p["abstand"].strip().lower() not in NICHT_GESTARTET]
        r_z.append({"rennen_id": rid, "datum": datum, "land": "TR", "rennbahn": bid, "rennbahn_name": bahn,
                    "startzeit": r["zeit"].zfill(5), "name": f"{r['nr']}. Koşu", "kategorie": r["kategorie"],
                    "disziplin": "Galopp", "distanz_m": r["distanz"] or "", "boden": r["boden"], "waehrung": "TRY",
                    "starter": len(gelaufen), "quelle": q})
        hinten = 0.0
        platz = 0
        for p in r["pferde"]:
            pid = pferd_id(p["pferd"])
            vater, _, mutter = p["abstammung"].partition("-")
            s_z.append({"rennen_id": rid, "pferd": pid, "pferd_name": p["pferd"], "startnr": p["nr"] or "",
                        "alter": p["alter"], "geschlecht": p["geschlecht"], "gewicht_kg": p["gewicht"] or "",
                        "jockey": p["jockey"], "trainer": p["trainer"], "vater": vater.strip(),
                        "mutter": mutter.strip(), "quelle": q})
            ns = p["abstand"].strip().lower() in NICHT_GESTARTET
            if ns:
                e_z.append({"rennen_id": rid, "pferd": pid, "status": "nichtstarter", "quelle": q})
                continue
            platz += 1
            e_z.append({"rennen_id": rid, "pferd": pid, "platz": platz,
                        "status": "beendet" if p["zeit_s"] else "nicht_beendet",
                        "abstand_laengen": round(hinten, 2) if platz > 1 else 0,
                        "zeit_s": p["zeit_s"] or "", "sp_dezimal": p["ganyan"] or "", "quelle": q})
            hinten += laengen(p["abstand"]) or 0.0
    zusammenfuehren("rennen", r_z)
    zusammenfuehren("starter", s_z)
    schreibe_zeilen("ergebnisse", e_z)
    return f"Ergebnis {datum} {bahn}: {len(r_z)} Rennen, {len(e_z)} Pferde"


def zusammenfuehren(tabelle: str, neu: list[dict]) -> None:
    """Wie schreibe_zeilen, aber leere Felder überschreiben vorhandene Werte nicht
    (Programm und Ergebnis ergänzen sich: Box und Besitzer kommen nur aus dem Programm)."""
    spec = SCHEMA[tabelle]
    fertig = []
    gruppen: dict[Path, list[dict]] = {}
    for z in neu:
        jahr = z["rennen_id"].split("-")[-2][:4]
        gruppen.setdefault(tabellen_pfad(tabelle, "TR", jahr), []).append(z)
    for pfad, zeilen in gruppen.items():
        bestand = {tuple(z[k] for k in spec["schluessel"]): z for z in lese_csv(pfad)}
        for z in zeilen:
            k = tuple(str(z.get(s, "")) for s in spec["schluessel"])
            alt = bestand.get(k, {})
            m = {s: (str(z[s]) if z.get(s) not in (None, "") else alt.get(s, "")) for s in spec["spalten"]}
            if alt.get("quelle") and alt["quelle"] != m["quelle"] and alt["quelle"] not in m["quelle"]:
                m["quelle"] = "+".join(sorted({alt["quelle"], z["quelle"]}))
            fertig.append(m)
    schreibe_zeilen(tabelle, fertig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordner", default=str(EINGANG))
    ap.add_argument("--behalten", action="store_true")
    a = ap.parse_args()
    ordner = Path(a.ordner)
    erledigt = ordner / "erledigt"
    dateien = sorted(p for p in ordner.iterdir() if p.is_file() and p.suffix.lower() in (".csv", ".pdf"))
    # erst Programme, dann Ergebnisse (damit Box und AGF schon da sind)
    dateien.sort(key=lambda p: (p.suffix.lower() != ".csv", p.name))
    fehler = 0
    for p in dateien:
        try:
            if p.suffix.lower() == ".csv":
                print(programm_importieren(p))
            elif "Sonuc" in p.name or "sonuc" in p.name.lower():
                print(ergebnis_importieren(p))
            else:
                print(f"Übersprungen (kein Ergebnis-PDF): {p.name}")
                continue
        except Exception as e:  # eine kaputte Datei soll die anderen nicht aufhalten
            fehler += 1
            print(f"FEHLER {p.name}: {e}")
            continue
        if not a.behalten:
            erledigt.mkdir(exist_ok=True)
            shutil.move(str(p), erledigt / p.name)
    if not dateien:
        print("Keine neuen TJK-Dateien in", ordner)
    return 1 if fehler else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
