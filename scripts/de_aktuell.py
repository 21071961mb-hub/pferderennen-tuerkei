"""Aktuelle Rennen Deutschland von deutscher-galopp.de holen (Starterlisten der nächsten Tage + Ergebnisse).

  python scripts/de_aktuell.py                      # -> daten/DE/aktuell.json (für die lokale Ansicht)
  SEITEN_CODE=... python scripts/de_aktuell.py --bin online/inhalt/de.bin   # verschlüsselt für die Online-Seite

Regeln: Die robots.txt von deutscher-galopp.de erlaubt die Renntag- und Rennseiten (gesperrt sind nur
Suchparameter und die PDF-Rennberichte). Wir laden langsam (eine Seite alle 3 Sekunden), nur die
Renntage der nächsten Tage und die gerade gelaufenen Rennen. Fertige Ergebnisse werden nicht noch
einmal geladen, sondern aus der letzten Datei übernommen (Archiv für Form, Jockey- und Trainerquoten).
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import gzip
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASIS = "https://www.deutscher-galopp.de"
UEBERSICHT = BASIS + "/gr/renntage/"
PAUSE = 3.0
TAGE_VORAUS = 10          # eine Woche + Wochenende danach
TAGE_ZURUECK = 4          # gelaufene Renntage, deren Ergebnisse geholt werden
ERSTLAUF_ZURUECK = 21     # beim ersten Lauf (noch kein Archiv) so weit zurück, damit Form-Daten da sind
ARCHIV_TAGE = 730         # so lange bleiben Ergebnisse im Archiv
QUOTEN_NACHHOLEN = 40     # je Lauf so viele ältere Ergebnisse ohne Wettquoten erneut lesen
UA = "Mozilla/5.0 (compatible; Pferderennen-Statistik privat; 1 Seite/3s)"

_letzter = [0.0]


def holen(url: str, timeout: int = 30) -> str:
    import requests
    warte = PAUSE - (time.time() - _letzter[0])
    if warte > 0:
        time.sleep(warte)
    for versuch in range(3):
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "de-DE,de"}, timeout=timeout)
            _letzter[0] = time.time()
            if r.status_code == 200:
                r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == "iso-8859-1" else r.encoding
                return r.text
            if r.status_code in (403, 404):
                raise RuntimeError(f"HTTP {r.status_code}: {url}")
        except RuntimeError:
            raise
        except Exception as e:  # Netzwerkfehler -> nochmal versuchen
            print("  Fehler:", e)
        time.sleep(PAUSE * (versuch + 2))
    raise RuntimeError("nicht erreichbar: " + url)


# ------------------------------------------------------------------ Hilfen zum Lesen
def text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def zahl(s: str | None) -> float | None:
    if not s:
        return None
    m = re.search(r"-?\d[\d.]*(?:,\d+)?", s)
    if not m:
        return None
    t = m.group(0)
    t = t.replace(".", "").replace(",", ".") if "," in t or re.fullmatch(r"\d{1,3}(\.\d{3})+", t) else t
    try:
        return float(t)
    except ValueError:
        return None


def ganz(x):
    return int(x) if x is not None and float(x).is_integer() else x


_BRUECHE = {"1/4": 0.25, "1/2": 0.5, "3/4": 0.75, "¼": 0.25, "½": 0.5, "¾": 0.75}
_WOERTER = {"kopf": 0.2, "k.kopf": 0.1, "kurzer kopf": 0.1, "hals": 0.3, "nase": 0.05, "leicht": None,
            "sicher": None, "überlegen": None, "totes rennen": 0.0, "weit": 20.0}


def laengen(s: str) -> float | None:
    """'3 3/4 Längen' -> 3.75; 'Kopf' -> 0.2; 'leicht' (Sieger) -> None."""
    t = (s or "").strip().lower()
    if not t:
        return None
    for w, v in _WOERTER.items():
        if t.startswith(w):
            return v
    m = re.match(r"(?:(\d+)\s*)?(1/4|1/2|3/4|¼|½|¾)", t)
    if m:
        return (float(m.group(1)) if m.group(1) else 0.0) + _BRUECHE[m.group(2)]
    m = re.match(r"(\d+(?:[.,]\d+)?)", t)
    return float(m.group(1).replace(",", ".")) if m else None


def iso(datum_de: str) -> str:
    t, m, j = datum_de.split(".")
    j = ("20" + j) if len(j) == 2 else j
    return f"{j}-{int(m):02d}-{int(t):02d}"


def slug(s: str) -> str:
    s = s.lower().replace("ü", "ue").replace("ö", "oe").replace("ä", "ae").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


# Wettarten in "Quoten zu 1 €: Siegwette 15,5 - Platzwette 4,1 / 3,9 / 3,4 - Zweierwette 103,3 - Dreierwette 930,4 - …"
_WETTEN = {"siegwette": "sieg", "platzwette": "platz", "zweierwette": "zweier", "dreierwette": "dreier",
           "viererwette": "vierer", "platz-zwilling-wette": "zwilling"}


def quoten(flach: str) -> dict | None:
    """Ausschüttungen je 1 € Einsatz von der Ergebnisseite (deutscher-galopp.de). Platz/Zwilling: Liste."""
    m = re.search(r"Quoten zu 1\s*€:?\s*(.+?)(?=ZEIT DES RENNENS|STARTZEIT|STARTER:|NICHTSTARTER|$)", flach)
    if not m:
        return None
    out = {}
    for teil in re.split(r"\s+-\s+", m.group(1)):
        k = re.match(r"([A-Za-zÄÖÜäöüß-]+)\s*(.*)$", teil.strip())
        if not k or k.group(1).lower() not in _WETTEN:
            continue
        art, rest = _WETTEN[k.group(1).lower()], k.group(2)
        werte = [zahl(x) for x in rest.split("/")]
        werte = [w for w in werte if w]
        if not werte:
            continue
        out[art] = werte if art in ("platz", "zwilling") else werte[0]
    return out or None


# ------------------------------------------------------------------ Seiten lesen
def lies_uebersicht(html: str) -> list[dict]:
    """Renntage (kommende und gelaufene) aus /gr/renntage/.

    Echte Seite: kommende Renntage als <li class="listEntry"><a href="/gr/renntage/ID/?d=JJJJMMTT"> mit
    <h3 class="listEntryTitle">Ort</h3>; gelaufene als Akkordeon "13.12.26 Dortmund" mit Rennlinks (s=R)
    und der Rennnummer in <div class="accordionRennNrInner">.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    tage: dict[tuple, dict] = {}
    for a in soup.find_all("a", href=True):
        m = re.search(r"/gr/renntage/(\d+)/?\?d=(\d{8})", a["href"])
        if not m:
            continue
        d = m.group(2)
        datum = f"{d[:4]}-{d[4:6]}-{d[6:]}"
        titel = a.find(class_="listEntryTitle")
        if titel is not None:
            ort = text(titel)
        else:
            t = text(a)
            ort = re.sub(r"\d{1,2}\.\d{1,2}\.(\d{2,4})?", " ", t)
            ort = re.split(r"\d", ort)[0].strip(" ,-·|")
        tage.setdefault((m.group(1), datum), {"id": m.group(1), "d": datum, "ort": ort or None})
    # gelaufene Renntage erscheinen nur über ihre Rennlinks (s=R)
    for a in soup.find_all("a", href=True):
        m = re.search(r"rennen\.php\?id=(\d+)&(?:amp;)?d=(\d{8})&(?:amp;)?s=R", a["href"])
        if not m:
            continue
        d = m.group(2)
        datum = f"{d[:4]}-{d[4:6]}-{d[6:]}"
        ort = None
        block = a.find_parent(class_="accordionContent")
        kopf = block.find_previous_sibling(class_="accordionHeader") if block is not None else None
        if kopf is None:  # einfachere Seiten: Überschrift "13.12.26 Dortmund" steht davor
            kopf = a.find_previous(string=re.compile(r"\d{1,2}\.\d{1,2}\.\d{2,4}\s+\S"))
        if kopf is not None:
            k = re.search(r"\d{1,2}\.\d{1,2}\.\d{2,4}\s+(.+)", kopf if isinstance(kopf, str) else text(kopf))
            ort = k.group(1).strip() if k else None
        key = ("R" + datum, datum)
        eintrag = tage.setdefault(key, {"id": None, "d": datum, "ort": ort, "rennen": [], "nr": {}})
        eintrag["ort"] = eintrag["ort"] or ort
        if m.group(1) not in eintrag.setdefault("rennen", []):
            eintrag["rennen"].append(m.group(1))
            nr = a.find(class_="accordionRennNrInner")
            nr = re.match(r"\s*(\d{1,2})", text(nr) if nr is not None else text(a))
            if nr:
                eintrag.setdefault("nr", {})[m.group(1)] = int(nr.group(1))
    return sorted(tage.values(), key=lambda x: x["d"])


def lies_renntag(html: str) -> list[dict]:
    """Rennen eines Renntags: id, Nr, Zeit, Name, Seite (S = Starter, R = Ergebnis).

    Echte Seite: alle Rennen stehen in EINEM <div class="rennen-row">; je Rennen ein
    <a class="rennenOuter"> mit .number, .rennen-headline, .rennen-kategorie und .rennen-daten
    (Uhrzeit, Preisgeld, Distanz, Starter). Deshalb zuerst im Link selbst suchen.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    out, gesehen = [], set()
    for a in soup.find_all("a", href=True):
        m = re.search(r"rennen\.php\?id=(\d+)&(?:amp;)?d=(\d{8})&(?:amp;)?s=([A-Z])", a["href"])
        if not m or m.group(1) in gesehen:
            continue
        gesehen.add(m.group(1))
        eigen = text(a)
        if a.find(class_="number") is not None or re.search(r"\b\d{1,2}:\d{2}\b", eigen):
            zeile, zt = a, eigen
        else:
            zeile = a.find_parent("tr") or a.find_parent("li") or a.parent
            zt = text(zeile)
        zeit = re.search(r"\b(\d{1,2}:\d{2})\b", zt)
        nr_el = zeile.find(class_="number")
        nr = re.match(r"\s*(\d{1,2})\b", text(nr_el) if nr_el is not None else zt)
        kopf = zeile.find(class_="rennen-headline")
        e = {"id": m.group(1), "datum": m.group(2), "s": m.group(3), "nr": int(nr.group(1)) if nr else None,
             "z": zeit.group(1) if zeit else None, "name": a.get("title") or (text(kopf) if kopf is not None else eigen)}
        kat = zeile.find(class_="rennen-kategorie")
        if kat is not None and text(kat):
            e["kat"] = text(kat)
        daten = text(zeile.find(class_="rennen-daten")) if zeile.find(class_="rennen-daten") is not None else ""
        md = re.search(r"(\d{1}\.\d{3}|\d{3,4})\s?m\b", daten)
        if md:
            e["dist"] = int(md.group(1).replace(".", ""))
        mp = re.search(r"(\d{1,3}(?:\.\d{3})+|\d{3,6})\s?€", daten)
        if mp:
            e["preis"] = int(mp.group(1).replace(".", ""))
        out.append(e)
    for i, r in enumerate(out, 1):
        if r["nr"] is None or r["nr"] > 20:
            r["nr"] = i
    return out


_SPALTEN = {
    "pl": ("pl", "platz"), "n": ("name", "pferd"), "nr": ("nr",), "gag": ("gag",), "box": ("box",),
    "a": ("alter",), "o": ("besitzer",), "t": ("trainer",), "j": ("reiter", "jockey"), "kg": ("gew", "gewicht"),
    "q": ("quote",), "ab": ("abstand",), "gw": ("gewinn",),
}


def _spalte(kopf: str) -> str | None:
    k = re.sub(r"[^a-zäöü]", "", kopf.lower())
    for key, namen in _SPALTEN.items():
        if any(k == n or (len(n) > 3 and k.startswith(n)) for n in namen):
            return key
    return None


_KUERZEL = r"\b(Am\.|Sb\.|Skl\.|Ohr\.|Blk\.|Bl\.|Sch\.|Zk\.|Vis\.|Zungenband|Ohrenkappe)"


def lies_rennen(html: str) -> dict:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for s in soup(["script", "style", "noscript"]):
        s.decompose()
    ganz_text = soup.get_text("\n", strip=True)
    flach = re.sub(r"\s+", " ", ganz_text)
    r: dict = {}
    # Rennkopf: echte Seite <span class="racetrack">, <span class="racetitle">, <span class="startzeit">,
    # <span class="header-right"> (Kategorie, Distanz, Preis, "Boden: …"). Die erste <h1> ist dort das Cookie-Fenster.
    bahn_el, titel_el = soup.find(class_="racetrack"), soup.find(class_="racetitle")
    if bahn_el is not None and titel_el is not None:
        r["bahn"], r["name"] = text(bahn_el).title() if text(bahn_el).isupper() else text(bahn_el), text(titel_el)
        for sp in soup.find(class_="container-racefacts").find_all(class_="header-right") if soup.find(class_="container-racefacts") else []:
            t = text(sp)
            if t.startswith("Boden:"):
                r["boden"] = t.split(":", 1)[1].strip()
            elif re.fullmatch(r"(\d{1}\.\d{3}|\d{3,4})\s?m", t):
                r["dist"] = int(re.sub(r"\D", "", t))
            elif re.fullmatch(r"[\d.]+\s?€", t):
                r["preis"] = int(re.sub(r"\D", "", t))
            elif not re.search(r"\d", t):
                r.setdefault("kat", t)
    else:
        for h in soup.find_all(["h1", "h2", "h3"]):
            kopf = text(h)
            if " - " in kopf and re.search(r"\d{1,2}\.\d{1,2}\.\d{4}", kopf):
                r["bahn"], r["name"] = kopf.split(" - ", 1)
                r["name"] = re.split(r"\d{1,2}\.\d{1,2}\.\d{4}", r["name"])[0].strip()
                break
    m = re.search(r"(\d{1,2}\.\d{1,2}\.\d{4}),?\s+(\d{1,2}:\d{2})", flach)
    if m:
        r["d"], r["z"] = iso(m.group(1)), m.group(2)
    # Zeile "Ausgleich IV, 1.200 m, 6.000 €, Boden: Sand (nass)"
    for zeile in ganz_text.split("\n"):
        teile = [t.strip() for t in zeile.split(",")]
        if len(teile) >= 3 and re.search(r"\d[\d.]*\s?m\b", zeile) and ("€" in zeile or "Boden" in zeile) and len(zeile) < 160:
            if not re.search(r"\d", teile[0]) and " - " not in teile[0]:
                r.setdefault("kat", teile[0])
            break
    m = re.search(r"(\d{1}\.\d{3}|\d{3,4})\s?m\b", flach)
    if m and "dist" not in r:
        r["dist"] = int(m.group(1).replace(".", ""))
    m = re.search(r"(\d{1,3}(?:\.\d{3})+|\d{3,6})\s?€", flach)
    if m and "preis" not in r:
        r["preis"] = int(m.group(1).replace(".", ""))
    if "boden" not in r:
        for zeile in ganz_text.split("\n"):
            m = re.search(r"Boden:\s*(.+)$", zeile)
            if m and len(zeile) < 160:
                r["boden"] = re.split(r",|\s+(?:MEHR|Für|Status)\b", m.group(1))[0].strip()
                break
    m = re.search(r"Status:\s*([A-ZÄÖÜa-zäöüß]+(?: Starterfeld| Starterangabe)?)", flach)
    if m:
        r["status"] = m.group(1).strip()
    m = re.search(r"ZEIT DES RENNENS:\s*([\d:,.]+)", flach)
    if m:
        z = m.group(1).replace(",", ".")
        teile = z.split(":")
        try:
            r["zeit_s"] = round(sum(float(x) * 60 ** i for i, x in enumerate(reversed(teile))), 2)
        except ValueError:
            pass
    q = quoten(flach)
    if q:
        r["quoten"] = q
    m = re.search(r"NICHTSTARTER:\s*([^A-Z]{0,200}?)(?=\s+[A-ZÄÖÜ]{4,}|$)", flach)
    if m and m.group(1).strip(" -:"):
        r["ns_text"] = m.group(1).strip()

    # Tabelle mit Pferden: die erste, deren Kopf "Name" und "Trainer"/"Reiter" enthält
    pferde = []
    for tab in soup.find_all("table"):
        kopf_zellen = tab.find_all("th")
        if not kopf_zellen:
            erste = tab.find("tr")
            kopf_zellen = erste.find_all(["td", "th"]) if erste else []
        spalten = [_spalte(text(c)) for c in kopf_zellen]
        if "n" not in spalten or not ({"t", "j"} & set(spalten)):
            continue
        for tr in tab.find_all("tr"):
            zellen = tr.find_all("td")
            if len(zellen) < len([s for s in spalten if s]) - 1 or not zellen:
                continue
            p: dict = {}
            for sp, zelle in zip(spalten, zellen):
                if not sp:
                    continue
                tags = []
                if sp == "n":  # echte Seite: Ausrüstung als <span class="racecard-tag racecard-tag-skl">Skl.</span>
                    for tag in zelle.find_all("span", class_="racecard-tag"):
                        if text(tag):
                            tags.append(text(tag))
                        tag.decompose()
                t = text(zelle)
                if sp == "n":
                    ausr = tags + [k for k in re.findall(_KUERZEL, t) if k not in tags]
                    name = re.sub(_KUERZEL, "", t)
                    name = re.split(r"\s{2,}| \| ", name)[0].strip(" -")
                    if not name:
                        break
                    p["n"] = name
                    if ausr:
                        p["ausr"] = " ".join(ausr)
                elif sp == "kg":
                    p["kg"] = zahl(t)
                    m = re.search(r"Erl\.?\s*([\d,]+)", t)
                    if m:
                        p["erl"] = zahl(m.group(1))
                elif sp in ("nr", "box", "a", "pl"):
                    v = zahl(t)
                    if v is not None:
                        p[sp] = int(v)
                    elif sp == "pl" and t:
                        p["st"] = t
                elif sp in ("gag", "q", "gw"):
                    v = zahl(t)
                    if v is not None:
                        p[sp] = v
                elif sp == "ab":
                    if t:
                        p["abt"] = t
                        v = laengen(t)
                        if v is not None:
                            p["ab"] = v
                else:
                    if sp == "j" and re.search(r"\bErl\.?$", t):
                        t = re.sub(r"\s*\bErl\.?$", "", t)
                    if t and t != "-":
                        p[sp] = t
            if p.get("n"):
                pferde.append({k: ganz(v) if isinstance(v, float) else v for k, v in p.items() if v not in (None, "")})
        if pferde:
            break
    r["p"] = pferde
    r["erg"] = 1 if any("pl" in p for p in pferde) else 0
    return r


# ------------------------------------------------------------------ Verschlüsselung (wie seite_bauen.py)
RUNDEN = 600_000


# Ein Salt für alle Dateien dieser Seite: der Browser muss den (absichtlich langsamen) Schlüssel dann nur einmal
# berechnen statt für jede Datei. Der Salt darf öffentlich sein; jede Datei bekommt weiterhin ihren eigenen IV.
SALZ = hashlib.sha256(b"pferderennen-tuerkei/salz/1").digest()[:16]


class FalscherCode(SystemExit):
    """Datei ist da, lässt sich aber nicht öffnen. Der Lauf endet, statt mit leeren Daten weiterzumachen."""


@functools.lru_cache(maxsize=32)
def _schluessel(code: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=RUNDEN).derive(code.encode())


def verschluesseln(text_: str, code: str) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    return b"FB1" + SALZ + iv + AESGCM(_schluessel(code, SALZ)).encrypt(iv, gzip.compress(text_.encode("utf-8"), 9), None)


def entschluesseln(daten: bytes, code: str) -> str:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    assert daten[:3] == b"FB1"
    salt, iv, ct = daten[3:19], daten[19:31], daten[31:]
    return gzip.decompress(AESGCM(_schluessel(code, salt)).decrypt(iv, ct, None)).decode("utf-8")


def alte_daten(pfad_json: Path, pfad_bin: Path | None, code: str) -> dict:
    if pfad_bin and pfad_bin.exists() and code:
        try:
            return json.loads(entschluesseln(pfad_bin.read_bytes(), code))
        except Exception as e:   # nie mit leeren Daten weitermachen: das würde das Archiv überschreiben
            raise FalscherCode(f"{pfad_bin.name} lässt sich nicht öffnen ({type(e).__name__}). Passt SEITEN_CODE? Nichts geändert.")
    try:
        if pfad_json.exists():
            return json.loads(pfad_json.read_text(encoding="utf-8"))
    except Exception as e:
        print("Alte Daten nicht lesbar (fange neu an):", e)
    return {"rennen": []}


# ------------------------------------------------------------------ Ablauf
def _seitentext(html: str) -> str:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for x in soup(["script", "style", "noscript"]):
        x.decompose()
    return soup.get_text("\n", strip=True)


def endgueltig(r: dict) -> bool:
    """deutscher-galopp.de schreibt auf jede Rennseite einen Status („Endgültiges Starterfeld“, „Ergebnis“ …).
    Nur „Status: Ergebnis“ mit Plätzen gilt als endgültiges Ergebnis."""
    return bool(r.get("erg")) and (r.get("status") or "").strip() == "Ergebnis"


def einordnen(r: dict, rid: str, url: str, datum: str, eintrag: dict, ort: str | None) -> dict:
    """Gelesene Rennseite + Angaben aus der Renntag-Liste (bzw. dem alten Stand) -> Rennen im Format von de.bin."""
    r["id"], r["src"] = rid, url
    r.setdefault("d", datum)
    r.setdefault("z", eintrag.get("z"))
    r["nr"] = eintrag.get("nr") or r.get("nr")
    if eintrag.get("name") and (not r.get("name") or r["name"].rstrip().endswith(("...", "…"))):
        r["name"] = eintrag["name"]  # Rennseite kürzt lange Namen, die Renntag-Liste hat den vollen
    for k in ("kat", "dist", "preis"):  # Angaben aus der Renntag-Liste, falls die Rennseite sie nicht hat
        if not r.get(k) and eintrag.get(k):
            r[k] = eintrag[k]
    r["bahn"] = (r.get("bahn") or ort or "?").strip()
    r["b"] = slug(r["bahn"])
    return {k: v for k, v in r.items() if v not in (None, "", [])} | {"p": r["p"]}


# ------------------------------------------------------------------ Live am Renntag (scripts/live.py)
def vorl_einlauf(r: dict) -> list[int]:
    """Startnummern in Zielreihenfolge eines noch nicht endgültigen Ergebnisses (nur Anzeige „⏳“)."""
    return [p["nr"] for p in sorted(r.get("p") or [], key=lambda p: p.get("pl") or 99) if p.get("pl") and p.get("nr")]


ZWEITER_VERSUCH_PAUSE = 20
LIVE_WARTE_MIN = 20
LIVE_AUFGEBEN_MIN = 180


def start_zeit(r: dict) -> dt.datetime | None:
    z = r.get("z") or ""
    if not r.get("d") or not re.fullmatch(r"\d{1,2}:\d\d", z):
        return None
    hh, mm = map(int, z.split(":"))
    return dt.datetime.combine(dt.date.fromisoformat(r["d"]), dt.time(hh, mm))


def ist_offen(r: dict, jetzt: dt.datetime, warte: int = LIVE_WARTE_MIN, aufgeben: int = LIVE_AUFGEBEN_MIN) -> bool:
    """Heutiges Rennen ohne Ergebnis, Start mindestens `warte` Minuten vorbei (jetzt in deutscher Zeit)."""
    s = start_zeit(r)
    return (not r.get("erg") and s is not None and r["d"] == jetzt.date().isoformat() and bool(r.get("src"))
            and s + dt.timedelta(minutes=warte) <= jetzt <= s + dt.timedelta(minutes=aufgeben))


def live_ergebnisse(daten: dict, jetzt: dt.datetime, holen_=None, max_seiten: int = 12) -> list[dict]:
    """Nur die Ergebnisseiten der heutigen Rennen laden, die auf ihr Ergebnis warten (eine Seite je Rennen).
    Übernimmt nur „Status: Ergebnis“. Ändert `daten` direkt. Gibt die neu übernommenen Rennen zurück."""
    holen_ = holen_ or holen
    rennen = daten.setdefault("rennen", [])
    neu_liste, n, nochmal = [], 0, []
    plan = [(i, 1) for i, alt in enumerate(rennen) if ist_offen(alt, jetzt)]
    while plan or nochmal:
        if not plan:  # 2. Versuch bei Zeitüberschreitung/Netzfehler: kurz warten, längere Wartezeit je Seite
            print(f"  2. Versuch für {len(nochmal)} Rennen mit längerer Wartezeit")
            time.sleep(ZWEITER_VERSUCH_PAUSE)
            plan, nochmal = nochmal, []
        i, versuch = plan.pop(0)
        alt = rennen[i]
        if n >= max_seiten:
            break
        url = re.sub(r"s=[A-Z]$", "s=R", alt["src"])
        n += 1
        try:
            r = lies_rennen(holen_(url) if versuch == 1 else holen_(url, timeout=60))
        except Exception as e:
            print("  übersprungen:", url, e)
            if versuch == 1 and not str(e).startswith("HTTP 4"):
                nochmal.append((i, 2))  # am Ende der Runde noch einmal
            else:
                daten["fehler"] = daten.get("fehler", 0) + 1
            continue
        if not r.get("erg"):
            continue
        if not endgueltig(r):
            print(f"  {alt.get('bahn')} R{alt.get('nr')}: Plätze da, Status „{r.get('status')}“ -> ⏳ vorläufig angezeigt")
            v = vorl_einlauf(r)
            if v and alt.get("vorl") != v:
                alt["vorl"] = v
            continue
        eintrag = {k: alt.get(k) for k in ("z", "nr", "name", "kat", "dist", "preis")}
        fertig = einordnen(r, alt["id"], url, alt["d"], eintrag, alt.get("bahn"))
        rennen[i] = fertig
        s = start_zeit(alt)
        verz = round((jetzt - s).total_seconds() / 60) if s else None
        neu_liste.append({"id": alt["id"], "b": fertig.get("b"), "nr": fertig.get("nr"), "start": alt.get("z"), "verz_min": verz})
        einlauf = [str(p.get("nr")) for p in sorted(fertig["p"], key=lambda p: p.get("pl") or 99) if p.get("pl")][:4]
        print(f"  {fertig.get('bahn')} R{fertig.get('nr')} ({alt.get('z')}): Ergebnis übernommen, {verz} Min nach Start – Einlauf Nr. {'-'.join(einlauf)}")
    daten["seiten_live"] = n
    return neu_liste


def sammeln(alt: dict, heute: dt.date, jetzt: dt.datetime) -> dict:
    alt_r = {r["id"]: r for r in alt.get("rennen", [])}
    neu: dict[str, dict] = {}
    # Archiv: fertige Ergebnisse übernehmen
    grenze = (heute - dt.timedelta(days=ARCHIV_TAGE)).isoformat()
    for rid, r in alt_r.items():
        if r.get("erg") and r.get("d", "") >= grenze:
            neu[rid] = r

    print("Übersicht:", UEBERSICHT)
    tage = lies_uebersicht(holen(UEBERSICHT))
    zurueck = TAGE_ZURUECK if any(r.get("erg") for r in neu.values()) else ERSTLAUF_ZURUECK
    von, bis = (heute - dt.timedelta(days=zurueck)).isoformat(), (heute + dt.timedelta(days=TAGE_VORAUS)).isoformat()
    fehler = 0
    for tag in tage:
        if not (von <= tag["d"] <= bis):
            continue
        if tag.get("id"):
            url = f"{BASIS}/gr/renntage/{tag['id']}/?d={tag['d'].replace('-', '')}"
            print("Renntag:", tag["d"], tag.get("ort") or "", url)
            try:
                liste = lies_renntag(holen(url))
            except Exception as e:
                print("  übersprungen:", e); fehler += 1; continue
        else:
            liste = [{"id": i, "datum": tag["d"].replace("-", ""), "s": "R", "nr": tag.get("nr", {}).get(i), "z": None,
                      "name": None} for i in tag.get("rennen", [])]
        for eintrag in liste:
            rid = "DE-" + eintrag["id"]
            if rid in neu and neu[rid].get("erg"):
                continue  # Ergebnis schon da
            seite = eintrag["s"]
            # heutiges Rennen, Start ist vorbei -> Ergebnis versuchen
            if seite == "S" and tag["d"] == heute.isoformat() and eintrag.get("z"):
                hh, mm = map(int, eintrag["z"].split(":"))
                if jetzt >= dt.datetime.combine(heute, dt.time(hh, mm)) + dt.timedelta(minutes=20):
                    seite = "R"
            if seite == "S" and tag["d"] < heute.isoformat():
                seite = "R"
            url = f"{BASIS}/gr/renntage/rennen.php?id={eintrag['id']}&d={eintrag['datum']}&s={seite}"
            try:
                r = lies_rennen(holen(url))
                if seite == "R" and not r["p"]:
                    r = lies_rennen(holen(url[:-1] + "S"))
                if r["erg"] and tag["d"] >= heute.isoformat() and not endgueltig(r):
                    # am Renntag selbst nur endgültige Ergebnisse: Plätze wieder weg, als Starterliste behalten
                    print(f"  {tag['d']} R{eintrag.get('nr')}: Ergebnis noch nicht endgültig (Status {r.get('status')}) – später")
                    if vorl_einlauf(r):
                        r["vorl"] = vorl_einlauf(r)
                    for p in r["p"]:
                        p.pop("pl", None)
                    r["erg"] = 0
                    r.pop("quoten", None)
            except Exception as e:
                print("  Rennen übersprungen:", url, e); fehler += 1; continue
            neu[rid] = einordnen(r, rid, url, tag["d"], eintrag, tag.get("ort"))
            r = neu[rid]
            print(f"  {r['d']} {r.get('z')} {r['bahn']} R{r.get('nr')}: {len(r['p'])} Pferde{' (Ergebnis)' if r['erg'] else ''}")
    # Ältere Ergebnisse ohne Wettquoten (vor Dez. 2026 nicht gelesen): nach und nach nachholen (virtuelle Wetten)
    nach = [r for r in neu.values() if r.get("erg") and "quoten" not in r and not r.get("ohne_quoten") and r.get("src")]
    for r in sorted(nach, key=lambda r: r.get("d", ""), reverse=True)[:QUOTEN_NACHHOLEN]:
        try:
            q = quoten(re.sub(r"\s+", " ", _seitentext(holen(r["src"]))))
        except Exception as e:
            print("  Quoten nicht geholt:", r["src"], e); fehler += 1; continue
        if q:
            r["quoten"] = q
        else:
            r["ohne_quoten"] = 1
    rennen = sorted(neu.values(), key=lambda r: (r.get("d", ""), r.get("b", ""), r.get("z") or "", r.get("nr") or 0))
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "quelle": "deutscher-galopp.de",
            "rennen": rennen, "fehler": fehler}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "DE" / "aktuell.json"))
    ap.add_argument("--bin", default=None, help="verschlüsselte Ausgabe (braucht SEITEN_CODE)")
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – die verschlüsselte Datei wird nicht geschrieben.")
        return 0
    try:
        import zoneinfo
        jetzt = dt.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin")).replace(tzinfo=None)
    except Exception:
        jetzt = dt.datetime.utcnow() + dt.timedelta(hours=1)
    alt = alte_daten(pfad_json, pfad_bin, code)
    daten = sammeln(alt, jetzt.date(), jetzt)
    for k in ("live_log", "live_stand"):  # Protokoll der Live-Ergebnisse (scripts/live.py) behalten
        if alt.get(k):
            daten[k] = alt[k]
    vorher = {r["id"] for r in alt.get("rennen", []) if r.get("erg")}
    log = daten.setdefault("live_log", {})
    for r in daten["rennen"]:  # heutige Ergebnisse aus diesem Lauf: Verzögerung nach dem Start merken
        if r.get("erg") and r.get("d") == jetzt.date().isoformat() and r["id"] not in vorher and r["id"] not in log:
            s = start_zeit(r)
            log[r["id"]] = {"gefunden": daten["stand"], "verz_min": round((jetzt - s).total_seconds() / 60) if s else None, "lauf": "voll"}
    if not log:
        daten.pop("live_log")
    kommend = [r for r in daten["rennen"] if r.get("d", "") >= jetzt.date().isoformat()]
    print(f"Fertig: {len(daten['rennen'])} Rennen gesamt, {len(kommend)} heute/kommend, {daten['fehler']} Fehler")
    if not daten["rennen"]:
        print("Keine Rennen gelesen – vermutlich hat sich die Seite geändert. Nichts überschrieben.")
        return 1
    txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    if pfad_bin:
        pfad_bin.parent.mkdir(parents=True, exist_ok=True)
        pfad_bin.write_bytes(verschluesseln(txt, code))
        print("Geschrieben:", pfad_bin)
    else:
        pfad_json.parent.mkdir(parents=True, exist_ok=True)
        pfad_json.write_text(txt, encoding="utf-8")
        print("Geschrieben:", pfad_json)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
