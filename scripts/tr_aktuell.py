"""Aktuelle Rennen Türkei von yenibeygir.com holen (Programm der nächsten Tage + Ergebnisse).

  python scripts/tr_aktuell.py                      # -> daten/TR_AKTUELL/aktuell.json (für die lokale Ansicht)
  SEITEN_CODE=... python scripts/tr_aktuell.py --bin online/inhalt/tr.bin   # verschlüsselt für die Online-Seite

Regeln: tjk.org wird NIE abgerufen. Die robots.txt von yenibeygir.com sperrt nur Offline-Downloader
(HTTrack, WebZIP …), keinen normalen Abruf. Wir laden langsam (eine Seite alle 3 Sekunden, höchstens
MAX_SEITEN je Lauf): das Programm von heute und den nächsten 2 Tagen und die Ergebnisse der letzten Tage.
Fertige Ergebnisse werden nicht noch einmal geladen, sondern aus der letzten Datei übernommen.

Seiten:
  /TT-MM-JJJJ                 Programm der ersten Bahn des Tages, Reiter (BultenTabs) zu den anderen Bahnen
  /TT-MM-JJJJ/<bahn>          Programm einer Bahn (alle Koşular mit Tabellen)
  /TT-MM-JJJJ/<bahn>/sonuclar Ergebnisse einer Bahn

Das Datenformat ist dasselbe wie window.DATEN.rennen aus den TJK-Dateien, damit die Seite beides
gleich behandeln kann (TJK-Dateien haben Vorrang, wenn ein Rennen doppelt vorkommt).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import alte_daten, verschluesseln  # noqa: E402  (gleiche Verschlüsselung wie de.bin)

ROOT = Path(__file__).resolve().parent.parent
BASIS = "https://yenibeygir.com"
PAUSE = 3.0
MAX_SEITEN = 60
TAGE_VORAUS = 2           # heute + 2 Tage Programm
TAGE_ZURUECK = 3          # Ergebnisse der letzten 3 Tage
ERSTLAUF_ZURUECK = 12     # erster Lauf (noch kein Archiv): weiter zurück, damit es Form-Daten gibt
ARCHIV_TAGE = 730
SCHLUESSEL = 2             # Version der Personen-Schlüssel (2 = voller Name bzw. volles TJK-Kürzel)
UA = "Mozilla/5.0 (compatible; Pferderennen-Statistik privat; 1 Seite/3s)"

# Bahn-Kürzel wie in den TJK-Daten (app.js BAHNEN). Andere Bahnen (Ausland) werden übersprungen.
BAHNEN = {"istanbul": "İstanbul", "ankara": "Ankara", "izmir": "İzmir", "adana": "Adana", "bursa": "Bursa",
          "kocaeli": "Kocaeli", "antalya": "Antalya", "elazig": "Elazığ", "diyarbakir": "Diyarbakır",
          "sanliurfa": "Şanlıurfa"}
BODEN = {"kum": "Kum", "çim": "Çim", "cim": "Çim", "sentetik": "Sentetik"}
LAENGEN = {"burun": 0.05, "kısa baş": 0.1, "baş": 0.2, "kafa": 0.2, "boyun": 0.3, "yarım b": 0.5, "uzak": 20.0}


class Grenze(Exception):
    """Höchstzahl Seiten für diesen Lauf erreicht."""


class Lader:
    def __init__(self, max_seiten: int = MAX_SEITEN, timeout: int = 30, versuche: int = 3):
        self.max, self.n, self.letzter, self.timeout, self.versuche = max_seiten, 0, 0.0, timeout, versuche

    def __call__(self, pfad: str) -> str:
        import requests
        if self.n >= self.max:
            raise Grenze(pfad)
        url = BASIS + pfad
        for versuch in range(self.versuche):
            warte = PAUSE - (time.time() - self.letzter)
            if warte > 0:
                time.sleep(warte)
            try:
                self.n += 1
                r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9,de;q=0.5"}, timeout=self.timeout)
                self.letzter = time.time()
                if r.status_code == 200:
                    r.encoding = "utf-8"
                    return r.text
                if r.status_code in (403, 404, 410):
                    raise RuntimeError(f"HTTP {r.status_code}: {url}")
            except RuntimeError:
                raise
            except Exception as e:  # Netzwerkfehler -> nochmal versuchen
                print("  Fehler:", e)
            if self.n >= self.max:
                raise Grenze(pfad)
            time.sleep(PAUSE * (versuch + 2))
        raise RuntimeError("nicht erreichbar: " + url)


# ------------------------------------------------------------------ kleine Hilfen
_TR = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")


def tr_slug(s: str) -> str:
    """'Şanlıurfa' -> 'sanliurfa', 'İZMİR KARTALI' -> 'izmir-kartali' (wie pferd_id der TJK-Daten)."""
    import unicodedata
    s = (s or "").translate(_TR).lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def pferd_id(name: str) -> str:
    return tr_slug(re.sub(r"\s*\([A-Z]{2,3}\)\s*$", "", (name or "").strip()))


def tr_upper(s: str) -> str:
    return (s or "").replace("i", "İ").replace("ı", "I").upper()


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


def text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def zahl(s) -> float | int | None:
    """'57,5' -> 57.5; '₺545.000' -> 545000; '4,20' -> 4.2."""
    t = (s or "").strip()
    m = re.search(r"\d[\d.]*(?:,\d+)?", t)
    if not m:
        return None
    t = m.group(0)
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        v = float(t)
    except ValueError:
        return None
    return int(v) if v.is_integer() else v


def zeit_s(t: str) -> float | None:
    """'1.23.12' (TJK-Schreibweise Min.Sek.Hundertstel) -> 83.12."""
    m = re.fullmatch(r"(\d)[.:](\d\d)[.,](\d\d)", (t or "").strip())
    return round(int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3)) / 100, 2) if m else None


def laengen(t: str) -> float | None:
    """'5 B' -> 5; '1,5 B' -> 1.5; 'Yarım B' -> 0.5; 'Boyun' -> 0.3."""
    s = (t or "").strip().lower()
    if not s:
        return None
    for w, v in LAENGEN.items():
        if s.startswith(w):
            return v
    m = re.match(r"(\d+(?:,\d+)?)\s*b", s)
    return float(m.group(1).replace(",", ".")) if m else None


def tr_datum(d: str) -> str:
    """'2026-12-19' -> '19-12-2026' (Adressen von yenibeygir)."""
    j, m, t = d.split("-")
    return f"{t}-{m}-{j}"


def sauber(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [])}


# ------------------------------------------------------------------ Seiten lesen
def lies_bahnen(soup, datum: str) -> tuple[str | None, list[str]]:
    """(diese Bahn, alle Bahnen des Tages) aus den Reitern <ul class="BultenTabs"> und dem Bülten/Sonuçlar-Knopf."""
    tt = tr_datum(datum)
    diese = None
    for a in soup.find_all("a", class_="graybuttonlink", href=True):
        m = re.match(rf"^/{tt}/([a-z]+)(?:/sonuclar)?$", a["href"])
        if m:
            diese = m.group(1)
            break
    tabs = soup.find("ul", class_="BultenTabs")
    alle = []
    if tabs is not None:
        for li in tabs.find_all("li"):
            a = li.find("a", href=True)
            m = re.match(rf"^/{tt}/([a-z]+)", a["href"]) if a is not None else None
            if m:
                alle.append(m.group(1))
            elif "selected" in (li.get("class") or []):
                name = re.sub(r"\s+(Yarışları|Sonuçları)$", "", text(li))
                diese = diese or tr_slug(name)
                alle.append(diese)
    if diese and diese not in alle:
        alle.insert(0, diese)
    if not diese:  # Überschrift "19 Aralık 2026, Cumartesi (Bugün) - Adana At Yarışı Bülteni"
        h2 = soup.find("h2")
        m = re.search(r"-\s*(.+?)\s+At Yarışı", text(h2))
        if m:
            diese = tr_slug(m.group(1))
            alle = alle or [diese]
    return diese, alle


def _kopf(div) -> dict:
    """Rennkopf .yarisHeader: Nr, Zeit, Art, Preis, Gruppe, Distanz + Boden."""
    k: dict = {}
    nr = div.find(class_="yarisNo")
    k["nr"] = zahl(text(nr))
    z = re.search(r"\b(\d{1,2}):(\d{2})\b", text(div.find(class_="yarisSaat")))
    k["z"] = f"{int(z.group(1)):02d}:{z.group(2)}" if z else None
    tur, grup = text(div.find(class_="yarisTur")), text(div.find(class_="yarisGrup"))
    k["kat"] = ", ".join(x for x in (tur, grup) if x) or None
    para = div.find(class_="yarisPara")
    k["preis"] = zahl(text(para)) if para is not None else None
    mp = div.find(class_="yarisMesafePist")
    t = text(mp.find("span")) if mp is not None and mp.find("span") is not None else text(mp)
    m = re.search(r"(\d{3,4})\s*(\w+)", t)
    if m:
        k["dist"] = int(m.group(1))
        k["boden"] = BODEN.get(m.group(2).lower(), m.group(2).title())
    zust = mp.find(class_="pistDurumu") if mp is not None else None
    if zust is not None and text(zust):
        k["zust"] = text(zust).strip("()")
    return k


def _spalten(tab) -> list[str]:
    return [text(th) for th in tab.find("thead").find_all("th")] if tab.find("thead") else []


def _name_zelle(td) -> dict:
    """At İsmi: Name, Ausrüstung (<sup>), Startnr in Klammern (Ergebnisse), Vater - Mutter (2. Zeile)."""
    p: dict = {}
    a = td.find("a", class_="atisimlink")
    if a is None:
        return p
    p["n"] = text(a)
    zeile = a.find_parent("div")
    ausr = [text(s) for s in zeile.find_all("sup") if text(s) and text(s) != "*"]
    if ausr:
        p["ausr"] = " ".join(ausr)
    rest = text(zeile)
    m = re.search(r"\((\d{1,2})\)", rest)
    if m:
        p["nr"] = int(m.group(1))
    if re.search(r"\(Koşmaz\)", rest, re.I):
        p["st"] = "nichtstarter"
    divs = [d for d in td.find_all("div") if d is not zeile and d.find("a") and not d.find("a", class_="atisimlink")]
    if divs:
        links = divs[0].find_all("a")
        if links:
            p["v"] = links[0].get("title") or text(links[0])
        if len(links) > 1:
            p["m"] = (links[1].get("title") or text(links[1])).split(" / ")[0].strip()
    return p


def _person(td, art: str) -> str | None:
    """Jokey: <a href="/jokey/..." title="MERT UYAR">M.Uyar</a>; Trainer: <a href="/antrenor/...">."""
    for a in td.find_all("a", href=True):
        if a["href"].startswith("/" + art + "/"):
            return a.get("title") or tr_upper(text(a))
    return None


def _form(td) -> str | None:
    """Son 10 Yarış -> TJK-Stil 'K3S5Ç8' (Buchstabe = Boden, Ziffer = Platz, 0 = 10. oder schlechter), letzte 6."""
    out = []
    for a in td.find_all("a"):
        t = text(a)
        if not re.fullmatch(r"\d", t):
            continue
        cls = a.get("class") or []
        b = "Ç" if "cimpist" in cls else "S" if "sentetik" in cls else "K"
        out.append(b + t)
    return "".join(out[-6:]) or None


def _bahis(div) -> list[list] | None:
    """Ausschüttungen unter dem Rennen (<div class="bahis_sonuc">), je Zeile [Art, Kombination, TL je 1 TL Einsatz,
    (Tevzi, bilen)]. Beispiele: "İKİLİ(2/6): 3,35 ₺" -> ["İKİLİ", "2/6", 3.35];
    "1. 6'LI GANYAN(6/1/2/10/5/8): 17.019,05 ₺ (Tevzi: 18.261.485 ₺ · 1.073 bilen)" -> ["1. 6'LI GANYAN", ..., 17019.05, 18261485, 1073].
    Wer nichts findet (ältere Seite, Rennen abgesagt), bekommt None."""
    box = div.find("div", class_="bahis_sonuc")
    if box is None:
        return None
    out = []
    for sp in box.find_all("span"):
        t = text(sp)
        m = re.match(r"^(.+?)\(([^)]*)\)\s*:\s*([\d.,]+)\s*₺(.*)$", t)
        if not m:
            continue
        zeile = [m.group(1).strip(), m.group(2).strip(), zahl(m.group(3))]
        rest = m.group(4)
        tv = re.search(r"Tevzi:\s*([\d.,]+)", rest)
        bl = re.search(r"([\d.]+)\s*bilen", rest)
        if tv or bl:
            zeile += [zahl(tv.group(1)) if tv else None, zahl(bl.group(1)) if bl else None]
        out.append(zeile)
    return out or None


def lies_rennen(html: str, datum: str) -> tuple[str | None, list[str], list[dict]]:
    """Programm- ODER Ergebnisseite einer Bahn lesen. Gibt (bahn, alle_bahnen_des_tages, rennen) zurück."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for s in soup(["script", "style", "svg", "noscript"]):
        s.decompose()
    bahn, alle = lies_bahnen(soup, datum)
    rennen = []
    for div in soup.find_all("div", id=re.compile(r"^kosu_\d+$")):
        kopf_el = div.find(class_="yarisHeader")
        tab = div.find("table", class_="kosanAtlar")
        if kopf_el is None or tab is None:
            continue
        k = _kopf(kopf_el)
        sp = _spalten(tab)
        ergebnis = "Sıra" in sp
        pferde = []
        for tr in tab.find("tbody").find_all("tr", recursive=False) if tab.find("tbody") else []:
            zellen = tr.find_all("td", recursive=False)
            if len(zellen) < len(sp) - 1:
                continue
            w = dict(zip(sp, zellen))
            p = _name_zelle(w.get("At İsmi")) if w.get("At İsmi") is not None else {}
            if not p.get("n"):
                continue
            no = text(w.get("No")) if "No" in w else ""
            if no.isdigit():
                p["nr"] = int(no)
            yas = text(w.get("Yaş"))
            m = re.match(r"(\d+)\s*y?([a-zçğıöşü]*)", yas)
            if m:
                p["a"] = int(m.group(1))
                if m.group(2):
                    p["g"] = m.group(2)[-1]
            kg = w.get("Kilo")
            if kg is not None:
                for s in kg.find_all("sup"):
                    s.decompose()
                p["kg"] = zahl(text(kg))
            if w.get("Jokey") is not None:
                p["jn"] = _person(w["Jokey"], "jokey")
            if w.get("Sahip/Antr.") is not None:
                p["tn"] = _person(w["Sahip/Antr."], "antrenor")
                o = w["Sahip/Antr."].find("a", href=re.compile(r"^/atsahibi/"))
                if o is not None:
                    p["o"] = text(o)
            p["box"] = zahl(text(w.get("Klv"))) if w.get("Klv") is not None else None
            if w.get("Hnd") is not None:
                p["hp"] = zahl(text(w["Hnd"]))
            if not ergebnis:
                if w.get("Son 10 Yarış") is not None:
                    p["form"] = _form(w["Son 10 Yarış"])
                gs = w.get("G/S20")
                if gs is not None:
                    teile = [text(s) for s in gs.find_all("span")]
                    if teile and teile[0].isdigit():
                        p["kgs"] = int(teile[0])
            else:
                sira = text(w.get("Sıra"))
                if sira.isdigit():
                    p["pl"] = int(sira)
                der = text(w.get("Derece"))
                if zeit_s(der) is not None:
                    p["zs"] = zeit_s(der)
                elif der and "koşmaz" in der.lower():
                    p["st"] = "nichtstarter"
                elif der and "pl" not in p:
                    p["st"] = der.lower()
                p["gy"] = zahl(text(w.get("Gny"))) if w.get("Gny") is not None else None
                agf = w.get("AGF")
                if agf is not None:
                    sp_ = agf.find("span")
                    m = re.match(r"([\d,]+)%", (sp_.get("title") or "") if sp_ is not None else "")
                    p["agf"] = zahl(m.group(1)) if m else zahl(text(agf))
                ab = text(w.get("Fark"))
                if ab:
                    p["abt"] = ab
                    p["ab"] = laengen(ab)
            pferde.append(sauber(p))
        if ergebnis:
            k["bs"] = _bahis(div)
        rennen.append(sauber(k) | {"p": pferde, "erg": 1 if any("pl" in p for p in pferde) else 0})
    return bahn, alle, rennen


def endgueltig(r: dict) -> bool:
    """Ergebnis ist endgültig, wenn Plätze UND die Ganyan-Ausschüttung da sind. TJK zahlt erst auf das
    bestätigte Ergebnis aus (nach Einspruch/Zielfoto); yenibeygir zeigt keinen eigenen Status
    („kesinleşti“) an. Die Ausschüttung ist deshalb unser Zeichen für „endgültig“."""
    return bool(r.get("erg")) and any(str(z[0]).strip().upper() == "GANYAN" for z in (r.get("bs") or []))


def vorl_einlauf(r: dict) -> list[int]:
    """Startnummern in Zielreihenfolge eines noch nicht endgültigen Ergebnisses (für „⏳ geçici sonuç“).
    Wird nur angezeigt; Statistik, Modell und virtuelle Wetten nutzen ausschließlich endgültige Ergebnisse."""
    return [p["nr"] for p in sorted(r.get("p") or [], key=lambda p: p.get("pl") or 99) if p.get("pl") and p.get("nr")]


# ------------------------------------------------------------------ in das Format der Seite bringen
def fertig_machen(r: dict, bahn: str, datum: str, quelle: str, alt: dict | None) -> dict:
    """Rennen im Format von window.DATEN.rennen. Programmdaten (Form, Box, KGS) aus dem alten Stand behalten."""
    alt_p = {p["id"]: p for p in (alt or {}).get("p", [])}
    pferde = []
    for p in r["p"]:
        pid = pferd_id(p["n"])
        q = dict(alt_p.get(pid, {}))
        q.update({k: v for k, v in p.items() if k not in ("jn", "tn")})
        q["id"] = pid
        if p.get("jn"):
            q["j"] = person_key(p["jn"])
            q["jn"] = p["jn"]
        if p.get("tn"):
            q["t"] = person_key(p["tn"])
            q["tn"] = p["tn"]
        pferde.append(sauber(q))
    pferde.sort(key=lambda p: p.get("nr") or 99)
    z = r.get("z") or (alt or {}).get("z") or "00:00"
    out = {"id": f"TR-{bahn}-{datum.replace('-', '')}-{z.replace(':', '')}", "d": datum, "b": bahn,
           "bn": BAHNEN.get(bahn, bahn.title()), "z": z, "nr": r.get("nr"), "kat": r.get("kat"),
           "dist": r.get("dist"), "boden": r.get("boden"), "zust": r.get("zust"), "preis": r.get("preis"),
           "bs": r.get("bs") or (alt or {}).get("bs"),
           "prog": 1 if (alt or {}).get("prog") or any("form" in p or "box" in p for p in pferde) else 0,
           "erg": r.get("erg", 0), "src": BASIS + quelle, "p": pferde}
    for k in ("kat", "dist", "boden", "preis"):
        if out.get(k) in (None, "") and alt:
            out[k] = alt.get(k)
    return {k: v for k, v in out.items() if v not in (None, "")} | {"p": pferde}


# ------------------------------------------------------------------ Ablauf
def sammeln(alt: dict, heute: dt.date, jetzt: dt.datetime, laden=None, zurueck: int | None = None) -> dict:
    laden = laden or Lader()
    alt_r = {r["id"]: r for r in alt.get("rennen", []) if r.get("id")}
    neu: dict[str, dict] = {}
    grenze = (heute - dt.timedelta(days=ARCHIV_TAGE)).isoformat()
    for rid, r in alt_r.items():  # Archiv + zuletzt bekanntes Programm (wird unten erneuert)
        if r.get("d", "") >= grenze and (r.get("erg") or r.get("d", "") >= heute.isoformat()):
            neu[rid] = r
    tage = dict(alt.get("tage", {}))  # {"2026-12-18": {"bahnen": [...], "fertig": [...]}}
    fehler = 0
    hat_archiv = any(r.get("erg") for r in neu.values())
    if zurueck is None:
        zurueck = TAGE_ZURUECK if hat_archiv else ERSTLAUF_ZURUECK

    def nach_bahn_nr(d: str, b: str, nr) -> dict | None:
        for r in neu.values():
            if r.get("d") == d and r.get("b") == b and r.get("nr") == nr:
                return r
        return None

    def uebernehmen(bahn: str, datum: str, rennen: list[dict], pfad: str) -> int:
        n = 0
        for r in rennen:
            if datum >= heute.isoformat() and r.get("erg") and not endgueltig(r):
                print(f"  {datum} {bahn} R{r.get('nr')}: Ergebnis noch vorläufig (keine Ganyan-Ausschüttung) – später")
                bek = nach_bahn_nr(datum, bahn, r.get("nr"))
                if bek is not None and not bek.get("erg") and vorl_einlauf(r):
                    bek["vorl"] = vorl_einlauf(r)
                continue  # am Renntag selbst nur endgültige Ergebnisse
            alt_ = nach_bahn_nr(datum, bahn, r.get("nr"))
            fertig = fertig_machen(r, bahn, datum, pfad, alt_)
            if alt_ and alt_["id"] != fertig["id"]:
                neu.pop(alt_["id"], None)
            if alt_ and alt_.get("erg") and not fertig.get("erg"):
                continue  # Ergebnis nie durch Programm ersetzen
            neu[fertig["id"]] = fertig
            n += 1
        return n

    def tag_holen(datum: str, ergebnis: bool) -> None:
        nonlocal fehler
        tt = tr_datum(datum)
        info = tage.setdefault(datum, {"bahnen": [], "fertig": []})
        start = f"/{tt}/sonuclar" if ergebnis else f"/{tt}"
        offen = [b for b in info["bahnen"] if b not in info["fertig"]] if ergebnis and info["bahnen"] else None
        erledigt: set[str] = set()
        if offen is None:  # Bahnen des Tages noch unbekannt -> Startseite lesen
            try:
                bahn, alle, rennen = lies_rennen(laden(start), datum)
            except Grenze:
                raise
            except Exception as e:
                print("  übersprungen:", start, e); fehler += 1; return
            info["bahnen"] = sorted(set(info["bahnen"]) | {b for b in alle if b})
            if bahn:
                verarbeite(bahn, datum, rennen, start, ergebnis, info)
                erledigt.add(bahn)
            offen = [b for b in info["bahnen"] if b not in erledigt and not (ergebnis and b in info["fertig"])]
        for b in offen:
            if b not in BAHNEN:
                print(f"  {datum} {b}: keine türkische Bahn, übersprungen")
                continue
            pfad = f"/{tt}/{b}/sonuclar" if ergebnis else f"/{tt}/{b}"
            try:
                _, _, rennen = lies_rennen(laden(pfad), datum)
            except Grenze:
                raise
            except Exception as e:
                print("  übersprungen:", pfad, e); fehler += 1; continue
            verarbeite(b, datum, rennen, pfad, ergebnis, info)

    def verarbeite(bahn, datum, rennen, pfad, ergebnis, info):
        if bahn not in BAHNEN:
            print(f"  {datum} {bahn}: keine türkische Bahn, übersprungen")
            return
        n = uebernehmen(bahn, datum, rennen, pfad)
        mit_erg = sum(1 for r in rennen if r.get("erg"))
        pf = sum(len(r["p"]) for r in rennen)
        print(f"  {datum} {BAHNEN[bahn]}: {n} Rennen, {pf} Pferde{f', {mit_erg} mit Ergebnis' if ergebnis else ''}")
        # fertig = alle bekannten Rennen dieser Bahn an diesem Tag haben ein Ergebnis
        # (die Ergebnisseite zeigt während des Renntags nur die schon gelaufenen Rennen)
        bekannt = [r for r in neu.values() if r.get("d") == datum and r.get("b") == bahn]
        if ergebnis and datum < heute.isoformat() and bekannt and all(r.get("erg") for r in bekannt) \
                and bahn not in info["fertig"]:
            info["fertig"].append(bahn)

    try:
        # 1. Programm heute und die nächsten Tage
        for i in range(TAGE_VORAUS + 1):
            d = (heute + dt.timedelta(days=i)).isoformat()
            print("Programm:", d)
            tag_holen(d, ergebnis=False)
        # 2. Ergebnisse: heute (wenn das erste Rennen vorbei ist) und die letzten Tage
        heute_r = [r for r in neu.values() if r.get("d") == heute.isoformat() and r.get("z")]
        erstes = min((r["z"] for r in heute_r), default=None)
        if erstes:
            hh, mm = map(int, erstes.split(":"))
            if jetzt >= dt.datetime.combine(heute, dt.time(hh, mm)) + dt.timedelta(minutes=20):
                tage.setdefault(heute.isoformat(), {"bahnen": [], "fertig": []})
                print("Ergebnisse:", heute.isoformat())
                tag_holen(heute.isoformat(), ergebnis=True)
        for i in range(1, zurueck + 1):
            d = (heute - dt.timedelta(days=i)).isoformat()
            info = tage.get(d)
            if info and info.get("bahnen") and set(info["bahnen"]) & set(BAHNEN) <= set(info.get("fertig", [])):
                continue  # alle Ergebnisse dieses Tages schon im Archiv
            print("Ergebnisse:", d)
            tag_holen(d, ergebnis=True)
    except Grenze as g:
        print(f"Höchstzahl von {laden.max} Seiten erreicht (zuletzt {g}). Der Rest kommt beim nächsten Lauf.")

    # alte Tagesinfos aufräumen
    tage = {d: v for d, v in tage.items() if d >= (heute - dt.timedelta(days=40)).isoformat()}
    rennen = sorted(neu.values(), key=lambda r: (r.get("d", ""), r.get("b", ""), r.get("z") or "", r.get("nr") or 0))
    namen = {}
    for r in rennen:
        for p in r["p"]:
            for k, n in (("j", "jn"), ("t", "tn")):
                if p.get(k) and p.get(n):
                    namen[p[k]] = p[n]
    for r in rennen:  # volle Namen nur einmal in der Namen-Tabelle
        for p in r["p"]:
            p.pop("jn", None)
            p.pop("tn", None)
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "quelle": "yenibeygir.com",
            "rennen": rennen, "namen": namen, "tage": tage, "fehler": fehler, "seiten": laden.n}


# ------------------------------------------------------------------ Live am Renntag (scripts/live.py)
LIVE_WARTE_MIN = 20       # frühestens so lange nach dem Start nach dem Ergebnis sehen
LIVE_AUFGEBEN_MIN = 180   # danach übernimmt wieder der 3-Stunden-Lauf (z. B. abgesagtes Rennen)


def start_zeit(r: dict) -> dt.datetime | None:
    z = r.get("z") or ""
    if not r.get("d") or not re.fullmatch(r"\d{1,2}:\d\d", z) or z == "00:00":
        return None
    hh, mm = map(int, z.split(":"))
    return dt.datetime.combine(dt.date.fromisoformat(r["d"]), dt.time(hh, mm))


def ist_offen(r: dict, jetzt: dt.datetime, warte: int = LIVE_WARTE_MIN, aufgeben: int = LIVE_AUFGEBEN_MIN) -> bool:
    """Heutiges Rennen ohne Ergebnis, Start ist mindestens `warte` Minuten vorbei (jetzt in Türkei-Zeit)."""
    s = start_zeit(r)
    return (not r.get("erg") and s is not None and r["d"] == jetzt.date().isoformat()
            and s + dt.timedelta(minutes=warte) <= jetzt <= s + dt.timedelta(minutes=aufgeben))


def live_ergebnisse(daten: dict, jetzt: dt.datetime, laden=None) -> list[dict]:
    """Nur die Ergebnisseiten der heutigen Bahnen laden, auf denen ein Rennen auf sein Ergebnis wartet.
    Übernimmt nur endgültige Ergebnisse (siehe endgueltig). Ändert `daten` direkt.
    Gibt die neu übernommenen Rennen zurück: [{"id", "b", "nr", "start", "verz_min"}]."""
    laden = laden or Lader(10, timeout=25, versuche=1)   # der Wächter fragt alle 10 Minuten wieder, also hier nicht lange blockieren
    heute = jetzt.date().isoformat()
    rennen = daten.setdefault("rennen", [])
    namen = daten.setdefault("namen", {})
    bahnen = sorted({r["b"] for r in rennen if ist_offen(r, jetzt) and r.get("b") in BAHNEN})
    neu_liste, nochmal = [], []
    zweiter = None
    for runde in (1, 2):
        if runde == 2:
            if not nochmal:
                break
            # 2. Versuch bei Zeitüberschreitung/Netzfehler: kurz warten, längere Wartezeit je Seite
            print(f"  2. Versuch für {len(nochmal)} Bahn(en) mit längerer Wartezeit")
            time.sleep(ZWEITER_VERSUCH_PAUSE)
            zweiter = Lader(4, timeout=45, versuche=1) if isinstance(laden, Lader) else laden  # Tests geben eigene Lader mit
            bahnen, nochmal = nochmal, []
        for b in bahnen:
            pfad = f"/{tr_datum(heute)}/{b}/sonuclar"
            try:
                _, _, gelesen = lies_rennen((zweiter or laden)(pfad), heute)
            except Grenze:
                break
            except Exception as e:
                print("  übersprungen:", pfad, e)
                if runde == 1 and not str(e).startswith("HTTP 4"):
                    nochmal.append(b)
                else:
                    daten["fehler"] = daten.get("fehler", 0) + 1
                continue
            neu_liste += _uebernehmen_live(daten, rennen, namen, gelesen, b, heute, pfad, jetzt)
    daten["seiten_live"] = laden.n + (zweiter.n if zweiter is not None and zweiter is not laden else 0)
    return neu_liste


ZWEITER_VERSUCH_PAUSE = 20


def _uebernehmen_live(daten, rennen, namen, gelesen, b, heute, pfad, jetzt) -> list[dict]:
    neu_liste = []
    for r in gelesen:
        idx = next((i for i, x in enumerate(rennen) if x.get("d") == heute and x.get("b") == b and x.get("nr") == r.get("nr")), None)
        alt = rennen[idx] if idx is not None else None
        if alt is None or alt.get("erg") or not r.get("erg"):
            continue
        if not endgueltig(r):
            print(f"  {BAHNEN[b]} R{r.get('nr')}: Plätze da, aber noch keine Ganyan-Ausschüttung -> ⏳ vorläufig angezeigt")
            v = vorl_einlauf(r)
            if v and alt.get("vorl") != v:
                alt["vorl"] = v
            continue
        fertig = fertig_machen(r, b, heute, pfad, alt)
        fertig["id"] = alt["id"]  # Rennen-ID nie ändern (virtuelle Wetten verweisen darauf)
        for p in fertig["p"]:
            for k, n in (("j", "jn"), ("t", "tn")):
                if p.get(k) and p.get(n):
                    namen[p[k]] = p[n]
                p.pop(n, None)
        rennen[idx] = fertig
        s = start_zeit(alt)
        verz = round((jetzt - s).total_seconds() / 60) if s else None
        neu_liste.append({"id": alt["id"], "b": b, "nr": r.get("nr"), "start": alt.get("z"), "verz_min": verz})
        # öffentliches Log: nur Startnummern, keine Namen
        einlauf = [str(p.get("nr")) for p in sorted(fertig["p"], key=lambda p: p.get("pl") or 99) if p.get("pl")][:4]
        print(f"  {BAHNEN[b]} R{r.get('nr')} ({alt.get('z')}): Ergebnis übernommen, {verz} Min nach Start – Einlauf Nr. {'-'.join(einlauf)}")
    return neu_liste


def ergebnis_protokoll(alt: dict, daten: dict, jetzt: dt.datetime, lauf: str = "voll") -> None:
    """Heutige Rennen, die in diesem Lauf ihr Ergebnis bekommen haben, mit Verzögerung nach dem Start merken."""
    vorher = {r["id"] for r in alt.get("rennen", []) if r.get("erg")}
    stempel = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    log = daten.setdefault("live_log", {})
    for r in daten.get("rennen", []):
        if r.get("erg") and r.get("d") == jetzt.date().isoformat() and r["id"] not in vorher and r["id"] not in log:
            s = start_zeit(r)
            log[r["id"]] = {"gefunden": stempel, "verz_min": round((jetzt - s).total_seconds() / 60) if s else None, "lauf": lauf}
    if not log:
        daten.pop("live_log", None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "TR_AKTUELL" / "aktuell.json"))
    ap.add_argument("--bin", default=None, help="verschlüsselte Ausgabe (braucht SEITEN_CODE)")
    ap.add_argument("--max", type=int, default=MAX_SEITEN, help="höchstens so viele Seiten laden")
    ap.add_argument("--zurueck", type=int, default=None, help="Ergebnisse so viele Tage zurück nachholen (einmalig)")
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – die verschlüsselte Datei wird nicht geschrieben.")
        return 0
    try:
        import zoneinfo
        jetzt = dt.datetime.now(zoneinfo.ZoneInfo("Europe/Istanbul")).replace(tzinfo=None)
    except Exception:
        jetzt = dt.datetime.utcnow() + dt.timedelta(hours=3)
    alt = alte_daten(pfad_json, pfad_bin, code)
    if alt.get("rennen") and alt.get("schluessel") != SCHLUESSEL:
        # alte Personen-Schlüssel (erster Buchstabe + Nachname) waren mehrdeutig -> Archiv neu aufbauen
        print("Alte Personen-Schlüssel im Archiv – lade neu.")
        alt = {"rennen": []}
    alt_namen = alt.get("namen", {})
    daten = sammeln(alt, jetzt.date(), jetzt, Lader(a.max), a.zurueck)
    daten["namen"] = {**alt_namen, **daten["namen"]}
    daten["schluessel"] = SCHLUESSEL
    for k in ("live_log", "live_stand"):  # Protokoll der Live-Ergebnisse (scripts/live.py) behalten
        if alt.get(k):
            daten[k] = alt[k]
    ergebnis_protokoll(alt, daten, jetzt)
    if alt.get("pruefung"):  # Gegenprüfung (tr_check.py) behalten, sie wird danach erneuert
        ids = {r["id"] for r in daten["rennen"]}
        daten["pruefung"] = {k: v for k, v in alt["pruefung"].items() if k in ids}
    kommend = [r for r in daten["rennen"] if r.get("d", "") >= jetzt.date().isoformat()]
    erg = [r for r in daten["rennen"] if r.get("erg")]
    print(f"Fertig: {len(daten['rennen'])} Rennen gesamt, {len(kommend)} heute/kommend, {len(erg)} mit Ergebnis, "
          f"{daten['seiten']} Seiten geladen, {daten['fehler']} Fehler")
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
