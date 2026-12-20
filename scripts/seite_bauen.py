"""Baut die Statistik-Webseite (Türkei) aus den Tabellen unter daten/TR/.

  python scripts/seite_bauen.py                    # -> _site/ (ohne Zugangscode, nur zum Ansehen auf dem PC)
  SEITEN_CODE=... python scripts/seite_bauen.py online   # -> online/ verschlüsselt (das wird veröffentlicht)

Das Repo ist öffentlich. Deshalb werden die TJK-Daten nur auf dem PC verarbeitet; zu GitHub kommt
nur die verschlüsselte Seite im Ordner online/ (hochladen.ps1 erledigt alles).

Die Seite selbst rechnet im Browser: Kennzahlen, Gagnant-Matrix, Wahrscheinlichkeiten für Platz 1, 2, 3 …
und die Rückprüfung an gelaufenen Rennen. Hier werden nur die Daten zusammengestellt.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

from common import ROOT, SCHEMA, lese_csv

SEITE = ROOT / "seite"
ZIEL = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "_site")
RUNDEN = 600_000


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


def verschluesseln(text: str, code: str) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=RUNDEN).derive(code.encode())
    return b"FB1" + salt + iv + AESGCM(key).encrypt(iv, gzip.compress(text.encode("utf-8"), 9), None)


def code_passt(blob: bytes, code: str) -> bool:
    """True, wenn sich eine verschlüsselte Datei (FB1-Format) mit diesem Code öffnen lässt."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    if blob[:3] != b"FB1":
        return False
    salt, iv = blob[3:19], blob[19:31]
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=RUNDEN).derive(code.encode())
    try:
        AESGCM(key).decrypt(iv, blob[31:], None)
        return True
    except Exception:
        return False


def code_pruefen(code: str) -> bool:
    """Schutz gegen falschen Code: Die schon online liegenden Dateien (tr.bin/de.bin werden von GitHub
    mit dem echten Code erneuert) müssen sich mit dem neuen Code öffnen lassen. Gibt es keine, ist alles erlaubt."""
    ref = [ROOT / "online" / "inhalt" / n for n in ("tr.bin", "de.bin", "hk.bin", "seite.bin")]
    ref = [f for f in ref if f.exists()]
    return not ref or any(code_passt(f.read_bytes(), code) for f in ref)


def main() -> int:
    daten = daten_bauen()
    n_r = len(daten["rennen"])
    if n_r == 0:
        print("Keine Rennen – Seite wird nicht gebaut.")
        return 1
    html = (SEITE / "index.html").read_text(encoding="utf-8")
    js = (SEITE / "app.js").read_text(encoding="utf-8")
    daten_js = "window.DATEN=" + json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + ";"
    # Deutschland (aktuelle Rennen): letzter lokaler Stand als Startwert; online lädt die Seite inhalt/de.bin nach
    de_pfad = ROOT / "daten" / "DE" / "aktuell.json"
    de_js = "window.DE_AKTUELL=" + (de_pfad.read_text(encoding="utf-8").strip() if de_pfad.exists() else "null") + ";"
    hk_pfad = ROOT / "daten" / "HK" / "aktuell.json"   # Hongkong (scripts/hk_aktuell.py ohne --bin)
    de_js += "\nwindow.HK_AKTUELL=" + (hk_pfad.read_text(encoding="utf-8").strip() if hk_pfad.exists() else "null") + ";"
    # Türkei automatisch (yenibeygir.com): lokaler Stand als Startwert; online lädt die Seite inhalt/tr.bin nach
    tr_pfad = ROOT / "daten" / "TR_AKTUELL" / "aktuell.json"
    de_js += "\nwindow.TR_AKTUELL=" + (tr_pfad.read_text(encoding="utf-8").strip() if tr_pfad.exists() else "null") + ";"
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
    teile = (('<script src="i18n.js"></script>', (SEITE / "i18n.js").read_text(encoding="utf-8")),
             ('<script src="anleitung.js"></script>', (SEITE / "anleitung.js").read_text(encoding="utf-8")),
             ('<script src="daten.js"></script>', daten_js), ('<script src="de.js"></script>', de_js),
             ('<script src="app.js"></script>', js))
    for alt, neu in teile:
        assert html.count(alt) == 1, alt
        html = html.replace(alt, "<script>\n" + neu.replace("</script", "<\\/script") + "\n</script>")

    code = os.environ.get("SEITEN_CODE", "")
    if code and not code_pruefen(code):
        print("ABBRUCH: Der Zugangscode passt nicht zu den Dateien, die schon online liegen "
              "(falscher Code in SEITEN_CODE?). Es wurde nichts verändert.")
        return 1
    # inhalt/de.bin, tr.bin und hk.bin (werden von GitHub alle 3 Stunden erneuert) beim Neubau behalten
    # tr_archiv.bin (Jahres-Archiv, einmalig mit tr_archiv.py gebaut) ebenso
    behalten = {n: (ZIEL / "inhalt" / n).read_bytes() for n in ("de.bin", "tr.bin", "hk.bin", "tr_archiv.bin", "wetten_rueck.bin", "wetten_live.bin", "lauf.json", "pruef.bin", "yorum.bin")
                if (ZIEL / "inhalt" / n).exists()}
    code = os.environ.get("SEITEN_CODE", "")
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
        stand = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
        (ZIEL / "inhalt").mkdir()
        (ZIEL / "inhalt" / "seite.bin").write_bytes(verschluesseln(html, code))
        for n, inhalt in behalten.items():
            (ZIEL / "inhalt" / n).write_bytes(inhalt)
        huelle = (SEITE / "huelle.html").read_text(encoding="utf-8")
        huelle = (huelle.replace("%%TITEL%%", "Pferderennen-Statistik")
                  .replace("%%DATEI%%", f"inhalt/seite.bin?v={stand}").replace("%%RUNDEN%%", str(RUNDEN)))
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
