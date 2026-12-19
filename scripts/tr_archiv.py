"""Einmalig: türkische Ergebnisse eines ganzen Jahres von yenibeygir.com nachladen (Archiv).

  python scripts/tr_archiv.py laden --von 2025-12-19 --bis 2026-12-02     # langsam, kann abgebrochen und neu gestartet werden
  python scripts/tr_archiv.py bauen                                         # -> online/inhalt/tr_archiv.bin (braucht SEITEN_CODE)

Regeln wie tr_aktuell.py: tjk.org wird NIE abgerufen. yenibeygir.com robots.txt sperrt nur Offline-Downloader;
wir laden nur die Ergebnisseiten (/TT-MM-JJJJ/sonuclar und /TT-MM-JJJJ/<bahn>/sonuclar), eine Seite alle
PAUSE Sekunden, nacheinander. Der Zwischenstand liegt in daten/TR_AKTUELL/archiv_roh.json (bleibt auf dem PC),
fertige Tage werden beim Neustart übersprungen.

Das Archiv ist fest (ändert sich nicht mehr); neue Tage kommen weiter über tr_aktuell.py in tr.bin.
Die Seite lädt beide Dateien und führt sie über die Rennen-ID zusammen.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tr_aktuell as ta  # noqa: E402
from de_aktuell import verschluesseln  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ROH = ROOT / "daten" / "TR_AKTUELL" / "archiv_roh.json"
BIN = ROOT / "online" / "inhalt" / "tr_archiv.bin"
PAUSE = 3.5

# Diese Felder je Pferd reichen für Statistik, Rückprüfung und Form (Rest bleibt nur im Rohstand)
# Pferde werden als Listen in dieser Reihenfolge gespeichert (spart Platz); die id rechnet die Seite aus dem Namen
# (app.js pferdId = pferd_id hier). Fehlende Werte = null, null am Ende weggelassen.
PFERD_FELDER = ("n", "nr", "a", "g", "kg", "j", "t", "box", "hp", "pl", "zs", "gy", "agf", "ab", "v", "st", "o")  # o = Besitzer (Ranglisten)
# Von den Ausschüttungen nur, was die Rückprüfung braucht
BAHIS_BEHALTEN = ("GANYAN", "İKİLİ", "SIRALI İKİLİ")
RENNEN_FELDER = ("id", "d", "b", "bn", "z", "nr", "kat", "dist", "boden", "zust", "preis", "erg", "bs")


def lade_roh() -> dict:
    if ROH.exists():
        return json.loads(ROH.read_text(encoding="utf-8"))
    return {"tage": {}, "rennen": {}, "namen": {}}


def speichere_roh(roh: dict) -> None:
    ROH.parent.mkdir(parents=True, exist_ok=True)
    tmp = ROH.with_suffix(".tmp")
    tmp.write_text(json.dumps(roh, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(ROH)


def laden(von: dt.date, bis: dt.date, max_seiten: int) -> int:
    ta.PAUSE = PAUSE
    lader = ta.Lader(max_seiten)
    roh = lade_roh()
    tag = bis
    fehler = 0
    while tag >= von:  # vom neuesten zum ältesten Tag: bricht es ab, ist wenigstens die jüngste Zeit vollständig
        d = tag.isoformat()
        tag -= dt.timedelta(days=1)
        info = roh["tage"].get(d)
        if info and info.get("fertig"):
            continue
        tt = ta.tr_datum(d)
        info = {"bahnen": [], "geholt": [], "fertig": False}
        try:
            bahn, alle, rennen = ta.lies_rennen(lader(f"/{tt}/sonuclar"), d)
        except ta.Grenze:
            print("Seitenlimit erreicht."); break
        except Exception as e:
            print(" ", d, "übersprungen:", e); fehler += 1
            if "HTTP 404" in str(e):  # kein Renntag
                roh["tage"][d] = {"bahnen": [], "geholt": [], "fertig": True, "leer": True}
            continue
        info["bahnen"] = sorted({b for b in alle if b} | ({bahn} if bahn else set()))
        stuecke = [(bahn, rennen, f"/{tt}/sonuclar")] if bahn else []
        ok = True
        for b in info["bahnen"]:
            if b == bahn or b not in ta.BAHNEN:
                continue
            pfad = f"/{tt}/{b}/sonuclar"
            try:
                _, _, r2 = ta.lies_rennen(lader(pfad), d)
                stuecke.append((b, r2, pfad))
            except ta.Grenze:
                ok = False; break
            except Exception as e:
                print(" ", pfad, "Fehler:", e); fehler += 1; ok = False
        n = 0
        for b, rr, pfad in stuecke:
            if b not in ta.BAHNEN:
                continue
            for r in rr:
                if not r.get("erg"):
                    continue
                f = ta.fertig_machen(r, b, d, pfad, None)
                for p in f["p"]:
                    for k, nk in (("j", "jn"), ("t", "tn")):
                        if p.get(k) and p.get(nk):
                            roh["namen"][p[k]] = p.pop(nk)
                roh["rennen"][f["id"]] = f
                n += 1
            info["geholt"].append(b)
        info["fertig"] = ok
        roh["tage"][d] = info
        tr_bahnen = [b for b in info["bahnen"] if b in ta.BAHNEN]
        print(f"  {d}: {', '.join(tr_bahnen) or '-'} -> {n} Rennen  (Seiten bisher {lader.n})", flush=True)
        speichere_roh(roh)
        if not ok and lader.n >= lader.max:
            break
    speichere_roh(roh)
    tage_ok = sum(1 for v in roh["tage"].values() if v.get("fertig"))
    print(f"Fertig: {len(roh['rennen'])} Rennen im Rohstand, {tage_ok} Tage fertig, {lader.n} Seiten, {fehler} Fehler")
    return 0


def kompakt(roh: dict) -> dict:
    rennen = []
    for r in sorted(roh["rennen"].values(), key=lambda r: r["id"]):
        k = {f: r[f] for f in RENNEN_FELDER if r.get(f) not in (None, "", [])}
        if k.get("bs"):
            k["bs"] = [b for b in k["bs"] if b[0] in BAHIS_BEHALTEN or "6'LI" in b[0]]
        k["p"] = []
        for p in r["p"]:
            z = [p.get(f) if p.get(f) not in ("", []) else None for f in PFERD_FELDER]
            while z and z[-1] is None:
                z.pop()
            k["p"].append(z)
        rennen.append(k)
    tage = sorted(d for d, v in roh["tage"].items() if v.get("fertig"))
    ij, it = PFERD_FELDER.index("j"), PFERD_FELDER.index("t")
    personen = {p[i] for r in rennen for p in r["p"] for i in (ij, it) if len(p) > i}
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "quelle": "yenibeygir.com",
            "archiv": 2, "pf": list(PFERD_FELDER), "von": tage[0] if tage else None, "bis": tage[-1] if tage else None,
            "tage_fertig": len(tage), "schluessel": ta.SCHLUESSEL, "rennen": rennen,
            "namen": {k: v for k, v in roh["namen"].items() if k in personen}}


def bauen() -> int:
    code = os.environ.get("SEITEN_CODE", "")
    if not code:
        print("Kein SEITEN_CODE – tr_archiv.bin wird nicht geschrieben."); return 1
    daten = kompakt(lade_roh())
    txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    BIN.parent.mkdir(parents=True, exist_ok=True)
    BIN.write_bytes(verschluesseln(txt, code))
    print(f"{len(daten['rennen'])} Rennen {daten['von']} … {daten['bis']}, JSON {len(txt)//1024} KB -> "
          f"{BIN.name} {BIN.stat().st_size//1024} KB")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["laden", "bauen"])
    ap.add_argument("--von", default=None)
    ap.add_argument("--bis", default=None)
    ap.add_argument("--max", type=int, default=3000)
    a = ap.parse_args()
    if a.was == "bauen":
        return bauen()
    heute = dt.date.today()
    von = dt.date.fromisoformat(a.von) if a.von else heute - dt.timedelta(days=365)
    bis = dt.date.fromisoformat(a.bis) if a.bis else heute - dt.timedelta(days=1)
    return laden(von, bis, a.max)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
