"""Baut die Statistik-Webseite (Türkei) aus den Tabellen unter daten/TR/.

  python scripts/seite_bauen.py                    # -> _site/ (ohne Zugangscode, nur zum Ansehen auf dem PC)
  SEITEN_CODE=... python scripts/seite_bauen.py online   # -> online/ verschlüsselt (das wird veröffentlicht)
  SEITEN_CODE=... python scripts/seite_bauen.py erneuern # nur Programm (seite/) tauschen, Türkei-Tabellen aus der
                                                         # veröffentlichten Seite übernehmen (GitHub, seite_neu.yml)
  SEITEN_CODE_ALT=... SEITEN_CODE=... python scripts/seite_bauen.py umschluesseln   # neuer Zugangscode (code_aendern.ps1)

Das Repo ist öffentlich. Deshalb werden die TJK-Daten nur auf dem PC verarbeitet; zu GitHub kommt
nur die verschlüsselte Seite im Ordner online/ (hochladen.ps1 erledigt alles).

Die Seite selbst rechnet im Browser: Kennzahlen, Gagnant-Matrix, Wahrscheinlichkeiten für Platz 1, 2, 3 …
und die Rückprüfung an gelaufenen Rennen. Hier werden nur die Daten zusammengestellt.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

from common import ROOT, SCHEMA, lese_csv
from de_aktuell import RUNDEN, SALZ, entschluesseln, verschluesseln  # noqa: F401

SEITE = ROOT / "seite"
BEFEHL = sys.argv[1] if len(sys.argv) > 1 else "_site"
ZIEL = ROOT / ("online" if BEFEHL in ("erneuern", "umschluesseln") else BEFEHL)


def alle(tabelle: str, land: str = "TR") -> list[dict]:
    zeilen = []
    for pfad in sorted((ROOT / "daten" / land).glob(f"*/{SCHEMA[tabelle]['datei']}")):
        zeilen += lese_csv(pfad)
    return zeilen


def person_key(name: str) -> str:
    """Personen-Schlüssel: Name so vollständig wie geliefert, nur vereinheitlicht (groß, ohne AP/APR, ohne
    Leerzeichen nach Punkten). TJK: "M.S.ÇELİK", yenibeygir: "MEHMET SALİH ÇELİK". Kürzel und volle Namen
    führt erst die Seite zusammen, und nur wenn es eindeutig ist (app.js personZuordnung).
    Früher: erster Buchstabe + Nachname – damit wurden verschiedene Jockeys (Mehmet / Müslüm Çelik) eine Person."""
    n = (name or "").strip()
    n = re.sub(r"^Am\.\s*", "", n, flags=re.I)
    n = n.replace("i", "İ").replace("ı", "I").upper()
    n = re.sub(r"\s+(AP|APR|JR\.?)$", "", n)
    n = re.sub(r"\.\s+", ".", n)
    return re.sub(r"\s+", " ", n).strip()


def zeit_s(text: str) -> float | None:
    m = re.match(r"^(\d)[:.](\d\d)[.,](\d\d)$", (text or "").strip())
    return round(int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3)) / 100, 2) if m else None


def num(x):
    try:
        v = float(str(x).replace(",", "."))
        return int(v) if v.is_integer() else v
    except (TypeError, ValueError):
        return None


def daten_bauen() -> dict:
    rennen = {r["rennen_id"]: r for r in alle("rennen")}
    starter = defaultdict(list)
    for s in alle("starter"):
        starter[s["rennen_id"]].append(s)
    prog = {(p["rennen_id"], p["pferd"]): p for p in alle("tjk_programm")}
    erg = {(e["rennen_id"], e["pferd"]): e for e in alle("ergebnisse")}

    namen_j, namen_t = defaultdict(Counter), defaultdict(Counter)
    out = []
    for rid in sorted(rennen, key=lambda k: (rennen[k]["datum"], rennen[k]["rennbahn"], rennen[k]["startzeit"])):
        r = rennen[rid]
        pferde = []
        for s in sorted(starter[rid], key=lambda s: num(s["startnr"]) or 99):
            p = prog.get((rid, s["pferd"]), {})
            e = erg.get((rid, s["pferd"]), {})
            jk, tk = person_key(s["jockey"]), person_key(s["trainer"])
            namen_j[jk][s["jockey"]] += 1
            namen_t[tk][s["trainer"]] += 1
            pferde.append({k: v for k, v in {
                "id": s["pferd"], "n": s["pferd_name"], "nr": num(s["startnr"]), "box": num(s["box"]),
                "a": num(s["alter"]), "g": s["geschlecht"], "kg": num(s["gewicht_kg"]), "j": jk, "t": tk,
                "o": s["besitzer"], "v": s["vater"], "m": s["mutter"], "hp": num(p.get("hp") or s["rating"]),
                "agf": num(p.get("agf")), "form": p.get("form6") or None, "kgs": num(p.get("kgs")),
                "bz": zeit_s(p.get("beste_zeit", "")), "ausr": p.get("ausruestung") or None,
                "ds": 1 if p.get("tercihli_start") else None,
                "pl": num(e.get("platz")), "st": e.get("status") or None, "ab": num(e.get("abstand_laengen")),
                "zs": num(e.get("zeit_s")), "gy": num(e.get("sp_dezimal")),
            }.items() if v not in (None, "")})
        out.append({k: v for k, v in {
            "id": rid, "d": r["datum"], "b": r["rennbahn"], "bn": r["rennbahn_name"], "z": r["startzeit"],
            "nr": num(re.sub(r"\D", "", r["name"])), "kat": r["kategorie"], "dist": num(r["distanz_m"]),
            "boden": r["boden"], "preis": num(r["preisgeld"]),
            "prog": 1 if any("agf" in p or "box" in p for p in pferde) else 0,
            "erg": 1 if any("pl" in p for p in pferde) else 0, "p": pferde,
        }.items() if v not in (None, "")})
    personen = {k: c.most_common(1)[0][0] for d in (namen_j, namen_t) for k, c in d.items()}
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "rennen": out,
            "namen": personen}


def code_passt(blob: bytes, code: str) -> bool:
    """True, wenn sich eine verschlüsselte Datei (FB1-Format) mit diesem Code öffnen lässt."""
    if blob[:3] != b"FB1":
        return False
    try:
        entschluesseln(blob, code)
        return True
    except Exception:
        return False


def daten_aus_seite(html: str) -> dict:
    """window.DATEN (Türkei-Tabellen vom PC) aus einer fertigen Seite herauslesen."""
    m = re.search(r"<script>\nwindow\.DATEN=(.*?);\n</script>", html, flags=re.S)
    if not m:
        raise SystemExit("In der veröffentlichten Seite wurden keine Türkei-Tabellen gefunden. Nichts geändert.")
    return json.loads(m.group(1).replace("<\\/script", "</script"))


def salz_angleichen(code: str) -> None:
    """Große Dateien, die kein Lauf neu schreibt, auf den gemeinsamen Salt bringen (Browser rechnet den Schlüssel nur einmal)."""
    for n in ("tr_archiv.bin", "wetten_rueck.bin"):
        f = ROOT / "online" / "inhalt" / n
        if f.exists() and f.read_bytes()[3:19] != SALZ:
            f.write_bytes(verschluesseln(entschluesseln(f.read_bytes(), code), code))
            print("Neu verschlüsselt:", n)


def umschluesseln(alt: str, neu: str) -> int:
    """Alle Dateien vom alten auf den neuen Zugangscode umstellen: erst alles öffnen, dann erst schreiben."""
    if not alt or not neu:
        print("SEITEN_CODE_ALT und SEITEN_CODE werden gebraucht."); return 1
    if len(neu) < 12:
        print("Der neue Zugangscode muss mindestens 12 Zeichen haben. Nichts geändert."); return 1
    dateien = sorted((ROOT / "online" / "inhalt").glob("*.bin"))
    try:
        texte = {f: entschluesseln(f.read_bytes(), alt) for f in dateien}
    except Exception:
        print("Der bisherige Zugangscode passt nicht zu allen Dateien. Nichts geändert."); return 1
    fertig = {f: verschluesseln(txt, neu) for f, txt in texte.items()}
    for f, b in fertig.items():
        assert entschluesseln(b, neu) == texte[f]
    for f, b in fertig.items():
        f.write_bytes(b)
    print(f"{len(fertig)} Dateien auf den neuen Zugangscode umgestellt.")
    return 0


def code_pruefen(code: str) -> bool:
    """Schutz gegen falschen Code: Die schon online liegenden Dateien (tr.bin/de.bin werden von GitHub
    mit dem echten Code erneuert) müssen sich mit dem neuen Code öffnen lassen. Gibt es keine, ist alles erlaubt."""
    ref = [ROOT / "online" / "inhalt" / n for n in ("tr.bin", "de.bin", "hk.bin", "seite.bin")]
    ref = [f for f in ref if f.exists()]
    return not ref or any(code_passt(f.read_bytes(), code) for f in ref)


def main() -> int:
    code = os.environ.get("SEITEN_CODE", "")
    if BEFEHL == "umschluesseln":
        return umschluesseln(os.environ.get("SEITEN_CODE_ALT", ""), code)
    if BEFEHL == "erneuern":
        if not code:
            print("Kein SEITEN_CODE."); return 1
        daten = daten_aus_seite(entschluesseln((ZIEL / "inhalt" / "seite.bin").read_bytes(), code))
        salz_angleichen(code)
    else:
        daten = daten_bauen()
    n_r = len(daten["rennen"])
    if n_r == 0:
        print("Keine Rennen – Seite wird nicht gebaut.")
        return 1
    html = (SEITE / "index.html").read_text(encoding="utf-8")
    js = (SEITE / "app.js").read_text(encoding="utf-8")
    daten_js = "window.DATEN=" + json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + ";"
    # Aktuelle Rennen: online lädt die Seite inhalt/tr.bin, de.bin, hk.bin selbst. Nur die lokale Vorschau ohne Code bekommt
    # sie eingebettet (sonst würde jeder Besucher dieselben Daten doppelt laden).
    de_js = ""
    for name, ordner in (("DE_AKTUELL", "DE"), ("HK_AKTUELL", "HK"), ("US_AKTUELL", "US"), ("TR_AKTUELL", "TR_AKTUELL")):
        f = ROOT / "daten" / ordner / "aktuell.json"
        de_js += f"window.{name}=" + (f.read_text(encoding="utf-8").strip() if not code and f.exists() else "null") + ";\n"
    # Jahres-Archiv: online kommt es aus inhalt/tr_archiv.bin; nur die lokale Vorschau ohne Code bekommt es eingebettet
    archiv_roh = ROOT / "daten" / "TR_AKTUELL" / "archiv_roh.json"
    if not os.environ.get("SEITEN_CODE") and archiv_roh.exists():
        import tr_archiv
        de_js += "\nwindow.TR_ARCHIV=" + json.dumps(tr_archiv.kompakt(tr_archiv.lade_roh()), ensure_ascii=False,
                                                   separators=(",", ":")) + ";"
    # Virtuelle Wetten: online aus inhalt/wetten_*.bin; die lokale Vorschau ohne Code bekommt sie eingebettet
    if not os.environ.get("SEITEN_CODE"):
        for name, datei in (("WETTEN_RUECK", "wetten_rueck.json"), ("WETTEN_LIVE", "wetten_live.json")):
            f = ROOT / "daten" / "TR_AKTUELL" / datei
            if f.exists():
                de_js += f"\nwindow.{name}=" + f.read_text(encoding="utf-8").strip() + ";"
        f = ROOT / "daten" / "YORUM" / "aktuell.json"  # Tipps / Yorumcular (online: inhalt/yorum.bin)
        if f.exists():
            de_js += "\nwindow.YORUM_AKTUELL=" + f.read_text(encoding="utf-8").strip() + ";"
        f = ROOT / "daten" / "YORUM" / "tipps.json"  # automatische Tipps anderer Länder (online: inhalt/tipps.bin)
        if f.exists():
            de_js += "\nwindow.TIPPS_AKTUELL=" + f.read_text(encoding="utf-8").strip() + ";"
    teile = (('<script src="i18n.js"></script>', (SEITE / "i18n.js").read_text(encoding="utf-8")),
             ('<script src="anleitung.js"></script>', (SEITE / "anleitung.js").read_text(encoding="utf-8")),
             ('<script src="tippgeber.js"></script>', (SEITE / "tippgeber.js").read_text(encoding="utf-8")),
             ('<script src="daten.js"></script>', daten_js), ('<script src="de.js"></script>', de_js),
             ('<script src="app.js"></script>', js))
    for alt, neu in teile:
        assert html.count(alt) == 1, alt
        html = html.replace(alt, "<script>\n" + neu.replace("</script", "<\\/script") + "\n</script>")

    if code and not code_pruefen(code):
        print("ABBRUCH: Der Zugangscode passt nicht zu den Dateien, die schon online liegen "
              "(falscher Code in SEITEN_CODE?). Es wurde nichts verändert.")
        return 1
    # inhalt/de.bin, tr.bin und hk.bin (werden von GitHub alle 3 Stunden erneuert) beim Neubau behalten
    # tr_archiv.bin (Jahres-Archiv, einmalig mit tr_archiv.py gebaut) ebenso
    behalten = {n: (ZIEL / "inhalt" / n).read_bytes() for n in ("de.bin", "tr.bin", "hk.bin", "tr_archiv.bin", "wetten_rueck.bin", "wetten_live.bin", "lauf.json", "pruef.bin", "yorum.bin", "tipps.bin")
                if (ZIEL / "inhalt" / n).exists()}
    if ZIEL.name == "online" and not code:  # vor dem Leeren prüfen, damit online/ nicht leer zurückbleibt
        print("Für online/ ist ein Zugangscode nötig (SEITEN_CODE). Abbruch, damit nichts unverschlüsselt hochgeladen wird.")
        return 1
    # Ordner leeren statt löschen: unter Windows kann der Ordner selbst gesperrt sein (z. B. offenes Fenster)
    ZIEL.mkdir(exist_ok=True)
    for kind in ZIEL.iterdir():
        if kind.is_dir():
            shutil.rmtree(kind)
        else:
            kind.unlink()
    if code:
        (ZIEL / "inhalt").mkdir()
        (ZIEL / "inhalt" / "seite.bin").write_bytes(verschluesseln(html, code))
        for n, inhalt in behalten.items():
            (ZIEL / "inhalt" / n).write_bytes(inhalt)
        huelle = (SEITE / "huelle.html").read_text(encoding="utf-8")
        huelle = huelle.replace("%%TITEL%%", "Pferderennen-Statistik").replace("%%RUNDEN%%", str(RUNDEN))
        (ZIEL / "index.html").write_text(huelle, encoding="utf-8")
        print("Seite verschlüsselt (Zugangscode aus SEITEN_CODE).")
    else:
        (ZIEL / "index.html").write_text(html, encoding="utf-8")
        print("Seite OHNE Zugangscode gebaut (nur zum lokalen Ansehen).")
    # Bedienungsanleitung (DE/TR/EN) – enthält keine TJK-Daten, Bilder nur mit erfundenen Namen
    if (SEITE / "anleitung.html").exists():
        shutil.copy2(SEITE / "anleitung.html", ZIEL / "anleitung.html")
    if (SEITE / "anleitung-bilder").is_dir():
        shutil.copytree(SEITE / "anleitung-bilder", ZIEL / "anleitung-bilder")
    # App-Icon, Manifest (Startbildschirm) und Vorschaubild für WhatsApp/Mail
    if (SEITE / "app-icon").is_dir():
        shutil.copytree(SEITE / "app-icon", ZIEL / "app-icon")
    (ZIEL / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    (ZIEL / ".nojekyll").write_text("")
    mit_prog = sum(r["prog"] for r in daten["rennen"])
    mit_erg = sum(r["erg"] for r in daten["rennen"])
    print(f"Fertig: {ZIEL} · {n_r} Rennen ({mit_prog} mit Programm, {mit_erg} mit Ergebnis)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
