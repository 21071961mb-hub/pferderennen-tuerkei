"""Tipps / Yorumcular außerhalb der Türkei automatisch sammeln (USA und Hongkong). Türkei: yorum_aktuell.py.

  python scripts/tipps_aktuell.py                                    # -> daten/YORUM/tipps.json (lokal, nicht im Repo)
  SEITEN_CODE=... python scripts/tipps_aktuell.py --bin online/inhalt/tipps.bin

Quellen (am 01.01.2027 gelesen: robots.txt erlaubt diese Seiten, kein Verbot von Kopieren oder automatischem Abruf gefunden.
Das ist keine ausdrückliche Erlaubnis und keine Rechtsberatung. Verbietet eine Seite es später: hier aus QUELLEN nehmen):
  ultimatecapper.com  Reggie Garrett, 1 Pferd je Rennen, alle Bahnen in einem Tagesbeitrag
  racingdudes.com     Racing Dudes, 1 Pferd je Rennen, eine Seite je Bahn
  vsin.com            Ed Sehon, 1-4 Pferde je Rennen, ein Beitrag je Renntag
  predictem.com       Kenneth Strong, 3 Pferde je Rennen (nur Namen), eine Seite je Bahn
  tracksideprofits.com TracksideProfits, 1 Pferd je Rennen und manchmal ein Außenseiter ("Value play")
  e-ponies.com        Computer, nur die täglich wechselnden Gratis-Bahnen, die 3 besten je Rennen (robots.txt: 10 s Pause)
  hkdnform.com        Hongkong: 8 Experten mit je 4 Pferden je Rennen
Langsam: je Seite 3 s Pause, höchstens MAX_SEITEN Seiten je Lauf und Quelle; verschiedene Seiten laufen gleichzeitig. Sperrt eine Seite uns (403/503), wird sie nicht umgangen.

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
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import alte_daten, slug, verschluesseln  # noqa: E402
from yorum_aktuell import Grenze, Lader, text_zeilen  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MAX_SEITEN = 20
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


def tipp(d, bahn, nr, y, q, p, land="us") -> dict:
    return {"l": land, "d": d, "b": bahn_kern(bahn), "bn": bahn.strip(), "nr": int(nr), "y": y, "q": q, "p": p}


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


# ------------------------------------------------------------------ tracksideprofits.com
def ts_seite(html: str, d: str, bahn: str) -> list[dict]:
    """'9 Top pick Sparks Will Fly Franco M · …', danach 'Why Sparks Will Fly: …' (daher der Name ohne Jockey)."""
    rennen: dict[int, list] = {}
    nr = oben = None
    for z in text_zeilen(html):
        m = re.match(r"^Race\s+(\d{1,2})$", z)
        if m:
            nr, oben = int(m.group(1)), None
            continue
        if not nr:
            continue
        m = re.match(r"^(\d{1,2}[A-Z]?)\s+Top pick\s+(.+)$", z)
        if m:
            oben = (nummer(m.group(1)), m.group(2))
            continue
        m = re.match(r"^Why\s+(.{2,40}?):", z)
        if m and oben and oben[1].startswith(m.group(1)):
            rennen[nr] = [[oben[0], m.group(1)]]
            oben = None
        m = re.match(r"^Value play\s+(\d{1,2}[A-Z]?)\s+(.+?)\s+Bet at\b", z)
        if m and nr in rennen:
            rennen[nr].append([nummer(m.group(1)), m.group(2)])
    return [tipp(d, bahn, k, "TracksideProfits", "tracksideprofits.com", p) for k, p in sorted(rennen.items())]


def tracksideprofits(laden, heute: dt.date) -> list[dict]:
    basis, out = "https://picks.tracksideprofits.com", []
    tage = {(b, d) for b, d in re.findall(r"/([a-z-]+)-picks/(20\d\d-\d\d-\d\d)/", laden(basis + "/"))}
    tage |= {(b, heute.isoformat()) for b, _ in tage}      # die Startseite zeigt abends schon den nächsten Tag
    for b, d in sorted(tage, key=lambda x: (x[1], x[0]))[:18]:
        if d < heute.isoformat():
            continue
        try:
            html = laden(f"{basis}/{b}-picks/{d}/")
        except RuntimeError:          # Bahn hat an diesem Tag keine Rennen
            continue
        if datum_en(re.sub(r"<[^>]+>", " ", html)) == d:      # wirklich dieser Tag, keine Ersatzseite
            out += ts_seite(html, d, b.replace("-", " ").title())
    return out


# ------------------------------------------------------------------ e-ponies.com
def ep_links(html: str) -> list[tuple[str, str]]:
    """(Adresse, Datum) der Gratis-Bahnen: alles vor der Überschrift der bezahlten Liste."""
    a = html.find("trackCode=")
    ende = re.search(r">[^<]*Premium", html[a:]) if a >= 0 else None
    if not ende:                      # Aufbau geändert: lieber nichts als bezahlte Seiten
        return []
    out = {}
    for u in re.findall(r"""href=["']([^"']*/racing-picks/picks/\?[^"']*)["']""", html[max(0, a - 300):a + ende.start()]):
        u = u.replace("&#038;", "&").replace("&amp;", "&")
        d = re.search(r"sdate=(20\d\d-\d\d-\d\d)", u)
        if d:
            out[u if u.startswith("http") else "https://e-ponies.com" + u] = d.group(1)
    return list(out.items())


def ep_seite(html: str) -> list[dict]:
    z = text_zeilen(html)
    kopf = next((m for m in (re.match(r"^Picks and Stats - (.+?) - (\w+ \d{1,2}, 20\d\d)$", x) for x in z) if m), None)
    d = datum_en(kopf.group(2)) if kopf else None
    if not d:
        return []
    bahn = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", kopf.group(1))      # "FairGrounds"
    rennen, nr = {}, None
    for i, x in enumerate(z):
        m = re.match(r"^(\d{1,2})(?:st|nd|rd|th)$", x)
        if m:
            nr = int(m.group(1))
            continue
        m = re.match(r"^(.{2,40}?)\s*\([^)]*\)\s*\|", x)
        if nr and m and re.match(r"^\d{1,2}[A-Z]?$", z[i - 1]) and len(rennen.setdefault(nr, [])) < 3:
            rennen[nr].append([nummer(z[i - 1]), m.group(1).title().replace("'S", "'s").replace("’S", "’s")])
    return [tipp(d, bahn, k, "E-Ponies (Computer)", "e-ponies.com", p) for k, p in sorted(rennen.items()) if p]


def eponies(laden, heute: dt.date, pause: float = 7.5) -> list[dict]:
    out = []
    for u, d in ep_links(laden("https://e-ponies.com/racing-picks/"))[:8]:
        if d >= heute.isoformat():
            time.sleep(pause)         # mit den 3 s von Lader zusammen über 10 s (Crawl-delay)
            out += ep_seite(laden(u))
    return out


# ------------------------------------------------------------------ hkdnform.com (Hongkong)
def hkdn_seite(html: str) -> list[dict]:
    from bs4 import BeautifulSoup
    kopf = next((m for m in (re.match(r"^(20\d\d-\d\d-\d\d)\s+(Sha Tin|Happy Valley)\b", x) for x in text_zeilen(html)) if m), None)
    out = []
    if not kopf:
        return out
    for tab in BeautifulSoup(html, "html.parser").find_all("table"):
        zeilen = tab.find_all("tr")
        if not zeilen:
            continue
        spalten = [re.match(r"^R\s*(\d{1,2})\b", c.get_text(" ", strip=True)) for c in zeilen[0].find_all(["th", "td"])]
        for zeile in zeilen[1:]:
            zellen = zeile.find_all(["th", "td"])
            name = next(iter(zellen[0].stripped_strings), "") if zellen else ""
            for s, c in zip(spalten[1:], zellen[1:]):
                p = [[int(a), n.title().replace("'S", "'s").replace("’S", "’s")] for a, n in
                     re.findall(r"(\d{1,2})\s*\.\s*([A-Z].*?)(?=\s*\d{1,2}\s*\.\s*[A-Z]|$)", c.get_text(" ", strip=True))]
                if s and name and name.upper() != "MOST FAVOURED" and p:      # letzte Zeile = Zusammenzählung, kein Experte
                    out.append(tipp(kopf.group(1), kopf.group(2), s.group(1), name, "hkdnform.com", p, "hk"))
    return out


def hkdn(laden, heute: dt.date) -> list[dict]:
    out = []
    for u in list(dict.fromkeys(re.findall(r"https://hkdnform\.com/en/tips/[0-9a-f-]{36}", laden("https://hkdnform.com/sitemap-tips.xml"))))[:3]:
        out += hkdn_seite(laden(u))
    return out


QUELLEN = {"ultimatecapper.com": ultimatecapper, "racingdudes.com": racingdudes, "vsin.com": vsin, "predictem.com": predictem,
           "tracksideprofits.com": tracksideprofits, "e-ponies.com": eponies, "hkdnform.com": hkdn}


def sammeln(alt: dict, heute: dt.date, lader, quellen=None) -> dict:
    """Neue Tipps dazu, alte behalten. Tipps vergangener Renntage werden nie geändert (sonst könnte eine Seite nachträglich
    den Sieger eintragen). lader() gibt je Quelle einen eigenen Abrufer. Fällt eine Quelle aus, bleiben ihre bisherigen Tipps stehen."""
    d0, grenze, info, fehler, neu = heute.isoformat(), (heute - dt.timedelta(days=ARCHIV_TAGE)).isoformat(), {}, 0, {}
    spaet = (heute + dt.timedelta(days=7)).isoformat()
    quellen = quellen or QUELLEN
    with ThreadPoolExecutor(len(quellen)) as ex:
        laeufe = {q: ex.submit(f, lader(), heute) for q, f in quellen.items()}
    for q, lauf in laeufe.items():
        try:
            ts = [t for t in lauf.result() if d0 <= t["d"] <= spaet]
            info[q] = {"tipps": len(ts), "bahnen": len({(t["d"], t["b"]) for t in ts})}
            for t in ts:
                neu[(t["d"], t["b"], t["nr"], t["y"])] = t
        except Exception as e:
            fehler += 1
            info[q] = {"tipps": 0, "fehler": "Seitengrenze" if isinstance(e, Grenze) else str(e)[:120]}
    alle = {(t["d"], t["b"], t["nr"], t["y"]): t for t in alt.get("tipps", []) if t["d"] >= grenze and t["y"] != "MOST FAVOURED"}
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
    daten = sammeln(alte_daten(pfad_json, pfad_bin, code), heute, lambda: Lader(MAX_SEITEN))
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
