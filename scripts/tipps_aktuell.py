"""Tipps / Yorumcular außerhalb der Türkei automatisch sammeln (zuerst USA). Türkei: yorum_aktuell.py.

  python scripts/tipps_aktuell.py                                    # -> daten/YORUM/tipps.json (lokal, nicht im Repo)
  SEITEN_CODE=... python scripts/tipps_aktuell.py --bin online/inhalt/tipps.bin

Quellen (am 01.01.2027 gelesen: robots.txt erlaubt diese Seiten, kein Verbot von Kopieren oder automatischem Abruf gefunden.
Das ist keine ausdrückliche Erlaubnis und keine Rechtsberatung. Verbietet eine Seite es später: hier aus QUELLEN nehmen):
  ultimatecapper.com  Reggie Garrett, 1 Pferd je Rennen, alle Bahnen in einem Tagesbeitrag
  racingdudes.com     Racing Dudes, 1 Pferd je Rennen, eine Seite je Bahn
  vsin.com            Ed Sehon, 1-4 Pferde je Rennen, ein Beitrag je Renntag
  predictem.com       Kenneth Strong, 3 Pferde je Rennen (nur Namen), eine Seite je Bahn
Langsam: je Seite 3 s Pause, höchstens MAX_SEITEN Seiten je Lauf. Sperrt eine Seite uns (403/503), wird sie nicht umgangen.

Ein Tipp: {"l": "us", "d": "2027-01-01", "b": "belmont", "bn": "Belmont Park", "nr": 1, "y": "Reggie Garrett",
           "q": "ultimatecapper.com", "p": [[2, "Benediction"]]}
p = [Startnummer oder null, Name oder ""] in der Reihenfolge des Tippgebers. Die Webseite ordnet über den Namen der Startkarte zu.
Neues Land oder neue Quelle: eine Funktion (laden, heute) -> Liste von Tipps schreiben und in QUELLEN eintragen.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import alte_daten, slug, verschluesseln  # noqa: E402
from yorum_aktuell import Grenze, Lader, text_zeilen  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MAX_SEITEN = 40
ARCHIV_TAGE = 90
MONATE = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
FUELL = {"park", "downs", "racetrack", "race", "course", "racecourse", "racing", "raceway", "at", "the", "big", "a", "track"}
PREDICTEM = ["aqueduct", "belmont", "del-mar", "gulfstream", "los-alamitos", "oaklawn", "santa-anita", "saratoga", "woodbine"]


def bahn_kern(name: str) -> str:
    """'Belmont Park' und 'Belmont' -> 'belmont'. Gleiche Regel wie bahnKern() in app.js."""
    teile = slug(name).split("-")
    return "-".join(t for t in teile if t not in FUELL) or "-".join(teile)


def datum_en(text: str) -> str | None:
    """'Thursday, December 31st, 2026' oder 'friday-january-1st-2027' -> '2026-12-31'."""
    m = re.search(r"\b(" + "|".join(MONATE) + r")[\s-]+(\d{1,2})(?:st|nd|rd|th)?,?[\s-]+(20\d\d)\b", text, re.I)
    if not m:
        return None
    try:
        return dt.date(int(m.group(3)), MONATE.index(m.group(1).lower()) + 1, int(m.group(2))).isoformat()
    except ValueError:
        return None


def naechstes_jahr(monat: int, tag: int, heute: dt.date) -> str | None:
    """Datum ohne Jahr: das Jahr, in dem es am nächsten an heute liegt (Jahreswechsel)."""
    moeglich = []
    for j in (heute.year - 1, heute.year, heute.year + 1):
        try:
            moeglich.append(dt.date(j, monat, tag))
        except ValueError:
            pass
    return min(moeglich, key=lambda x: abs((x - heute).days)).isoformat() if moeglich else None


def nummer(s: str | None):
    """'2' -> 2, '1A' -> '1A' (gekoppelte Pferde in den USA)."""
    s = (s or "").strip().upper()
    return int(s) if s.isdigit() else s or None


def tipp(d, bahn, nr, y, q, p) -> dict:
    return {"l": "us", "d": d, "b": bahn_kern(bahn), "bn": bahn.strip(), "nr": int(nr), "y": y, "q": q, "p": p}


# ------------------------------------------------------------------ ultimatecapper.com
def uc_links(html: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r'href="(https://ultimatecapper\.com/todays-free-horse-picks-[a-z0-9-]+/)"', html)))


def uc_beitrag(html: str, d: str) -> list[dict]:
    out, bahn = [], None
    for z in text_zeilen(html):
        m = re.match(r"^(.{3,40}?)\s*[–—-]\s*\d{1,2}:\d\d\s*(?:[AP]M\s*)?[ECMP]S?T\b", z)
        if m:
            bahn = m.group(1)
            continue
        m = re.match(r"^Race\s+(\d{1,2})\s*:\s*(\d{1,2}[A-Z]?)\s+(\S.*)$", z)
        if m and bahn:
            out.append(tipp(d, bahn, m.group(1), "Reggie Garrett", "ultimatecapper.com", [[nummer(m.group(2)), m.group(3).strip()]]))
    return out


def ultimatecapper(laden, heute: dt.date) -> list[dict]:
    out = []
    for u in uc_links(laden("https://ultimatecapper.com/horses/"))[:6]:
        d = datum_en(u)
        if d and d >= heute.isoformat():
            out += uc_beitrag(laden(u), d)
    return out


# ------------------------------------------------------------------ racingdudes.com
def rd_bahnen(html: str) -> list[str]:
    return sorted(set(re.findall(r"racingdudes\.com/track/([a-z0-9-]+)/", html)))


def rd_seite(html: str, bahn: str) -> list[dict]:
    from bs4 import BeautifulSoup
    out, d = [], None
    for e in BeautifulSoup(html, "html.parser").find_all(["h2", "table"]):
        if e.name == "h2":
            d = datum_en(e.get_text(" ", strip=True))
            continue
        kopf = [x.get_text(strip=True).lower() for x in e.find_all("th")]
        if not d or kopf[:2] != ["race", "pick"]:
            continue
        for zeile in e.find_all("tr"):
            f = [x.get_text(" ", strip=True) for x in zeile.find_all("td")]
            m = re.match(r"^(\d{1,2}[A-Z]?)\s+(\S.*)$", f[1]) if len(f) > 1 and f[0].isdigit() else None
            if m:
                out.append(tipp(d, bahn, f[0], "Racing Dudes", "racingdudes.com", [[nummer(m.group(1)), m.group(2)]]))
    return out


def racingdudes(laden, heute: dt.date) -> list[dict]:
    out = []
    for b in rd_bahnen(laden("https://racingdudes.com/free-picks/"))[:14]:
        try:
            out += rd_seite(laden(f"https://racingdudes.com/track/{b}/"), b.replace("-", " ").title())
        except RuntimeError as e:      # eine Bahn fehlt: die anderen trotzdem
            print("  racingdudes:", e)
    return out


# ------------------------------------------------------------------ vsin.com
def vsin_links(html: str, heute: dt.date) -> list[tuple[str, str, str]]:
    """(Adresse, Datum, Bahn) der Beiträge ab heute."""
    out = {}
    for u in re.findall(r'href="(https://vsin\.com/horse-racing/[a-z0-9-]+/)"', html):
        m = re.search(r"/(?:horse-racing-picks-today-at-([a-z-]+?)|([a-z-]+?)-horse-racing-picks-and-predictions-today)-for-[a-z]+day-([a-z]+)-(\d{1,2})/$", u)
        if not m or m.group(3) not in MONATE:
            continue
        d = naechstes_jahr(MONATE.index(m.group(3)) + 1, int(m.group(4)), heute)
        if d and d >= heute.isoformat():
            out[u] = (u, d, (m.group(1) or m.group(2)).replace("-", " ").title())
    return list(out.values())


def vsin_beitrag(html: str, d: str, bahn: str) -> list[dict]:
    if not re.search(r"\bMr\.?\s*Ed\b", html, re.I):      # anderer Autor: nicht Ed Sehon zuschreiben
        return []
    rennen: dict[int, list] = {}
    nr = None
    for z in text_zeilen(html):
        m = re.match(r"^Race\s+(\d{1,2})\s*\(", z)
        if m:
            nr = int(m.group(1))
            continue
        if re.match(r"^Races\s+\d", z) or re.match(r"^Related\b", z):
            nr = None
        m = re.match(r"^R(\d{1,2}):\s*([\dA-Z, ]+?)\.?$", z)
        if m:
            rennen.setdefault(int(m.group(1)), [[nummer(x), ""] for x in re.findall(r"\d{1,2}[A-Z]?", m.group(2))])
            continue
        if nr:
            for a, n in re.findall(r"#(\d{1,2}[A-Z]?)\s+([A-Z0-9][A-Z0-9'’.\- ]*[A-Z0-9])(?![a-z])", z):
                p = rennen.setdefault(nr, [])
                if nummer(a) not in [x[0] for x in p]:
                    p.append([nummer(a), n.title().replace("’S", "’s").replace("'S", "'s")])
    return [tipp(d, bahn, k, "Ed Sehon", "vsin.com", p) for k, p in sorted(rennen.items()) if p]


def vsin(laden, heute: dt.date) -> list[dict]:
    out = []
    for u, d, bahn in vsin_links(laden("https://vsin.com/horse-racing/"), heute)[:6]:
        out += vsin_beitrag(laden(u), d, bahn)
    return out


# ------------------------------------------------------------------ predictem.com
def pt_seite(html: str) -> list[dict]:
    out, d, bahn, nr, namen = [], None, None, None, []

    def fertig():
        if d and bahn and nr and namen:
            out.append(tipp(d, bahn, nr, "Kenneth Strong", "predictem.com", [[None, n] for n in namen[:4]]))

    for z in text_zeilen(html):
        m = re.match(r"^(.{3,40}?) Picks for (.+)$", z)
        if m and datum_en(m.group(2)):
            fertig()
            nr, namen, bahn, d = None, [], m.group(1), datum_en(m.group(2))
            continue
        m = re.match(r"^Race\s+(\d{1,2})$", z)
        if m:
            fertig()
            nr, namen = int(m.group(1)), []
        elif nr:
            if len(z) <= 30 and not re.search(r"[.:!?]$", z):    # Pferdenamen: höchstens 18 Zeichen; Fließtext ist lang
                namen.append(z)
            else:                                                 # Begründung beginnt: Namen sind vollständig
                fertig()
                nr, namen = None, []
    fertig()
    return out


def predictem(laden, heute: dt.date) -> list[dict]:
    out = []
    for b in PREDICTEM:
        try:
            out += pt_seite(laden(f"https://www.predictem.com/horse-betting/{b}-picks/"))
        except RuntimeError as e:
            print("  predictem:", e)
    return out


QUELLEN = {"ultimatecapper.com": ultimatecapper, "racingdudes.com": racingdudes, "vsin.com": vsin, "predictem.com": predictem}


def sammeln(alt: dict, heute: dt.date, laden, quellen=None) -> dict:
    """Neue Tipps dazu, alte behalten. Tipps vergangener Renntage werden nie geändert (sonst könnte eine Seite nachträglich
    den Sieger eintragen). Fällt eine Quelle aus, bleiben ihre bisherigen Tipps stehen."""
    d0, grenze, info, fehler, neu = heute.isoformat(), (heute - dt.timedelta(days=ARCHIV_TAGE)).isoformat(), {}, 0, {}
    spaet = (heute + dt.timedelta(days=7)).isoformat()
    for q, f in (quellen or QUELLEN).items():
        try:
            ts = [t for t in f(laden, heute) if d0 <= t["d"] <= spaet]
            info[q] = {"tipps": len(ts), "bahnen": len({(t["d"], t["b"]) for t in ts})}
            for t in ts:
                neu[(t["d"], t["b"], t["nr"], t["y"])] = t
        except Exception as e:
            fehler += 1
            info[q] = {"tipps": 0, "fehler": "Seitengrenze" if isinstance(e, Grenze) else str(e)[:120]}
    alle = {(t["d"], t["b"], t["nr"], t["y"]): t for t in alt.get("tipps", []) if t["d"] >= grenze}
    alle.update(neu)
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "info": info, "fehler": fehler,
            "tipps": [alle[k] for k in sorted(alle)]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "YORUM" / "tipps.json"))
    ap.add_argument("--bin", default=None, help="verschlüsselte Ausgabe (braucht SEITEN_CODE)")
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – nichts geschrieben.")
        return 0
    import zoneinfo
    heute = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York")).date()
    daten = sammeln(alte_daten(pfad_json, pfad_bin, code), heute, Lader(MAX_SEITEN))
    # Das Protokoll ist öffentlich: nur Anzahlen, keine Tipps
    for q, i in daten["info"].items():
        print(f"  {q}: {i['tipps']} Tipps" + (f", {i['bahnen']} Renntage" if "bahnen" in i else "") + (f" – Fehler: {i['fehler']}" if "fehler" in i else ""))
    if daten["fehler"]:
        print(f"::warning::Tipps: {daten['fehler']} Quelle(n) ohne Antwort")
    txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    ziel = pfad_bin or pfad_json
    ziel.parent.mkdir(parents=True, exist_ok=True)
    if pfad_bin:
        ziel.write_bytes(verschluesseln(txt, code))
    else:
        ziel.write_text(txt, encoding="utf-8")
    print("Geschrieben:", ziel)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
