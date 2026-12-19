"""Yorumcular (Tipps) für die Türkei sammeln: heute und morgen, je Bahn und Koşu.

  python scripts/yorum_aktuell.py                                   # -> daten/YORUM/aktuell.json (lokal, nicht im Repo)
  SEITEN_CODE=... python scripts/yorum_aktuell.py --bin online/inhalt/yorum.bin --tr online/inhalt/tr.bin

Quellen (robots.txt jeweils geprüft, nur frei sichtbare Seiten, langsam: 1 Seite alle 3 s, höchstens
MAX_SEITEN Seiten je Lauf und Quelle-Gruppe):
  istinyeganyan.com  Tagesbeiträge je Hipodrom; jede Rubrik ("Sahanın İçinden", "Menajerin", …) = ein Yorumcu
  bankocu.net        BANKOCU-Kupon (statistisches Modell) = ein Yorumcu, Banko/Sürpriz aus der Begründung
  ganyantime2.com    Yazar tahminleri: 4 Autoren (Initialen) mit Altılı-Kupons je Koşu = je ein Yorumcu
  yenibeygir.com     öffentliche Kupons: Masse-% je Pferd, die besten Kuponcus (Bilanz) als weitere Yorumcular

Einheitliches Format eines Tipps:
  {"d": "2026-12-19", "b": "istanbul", "nr": 3, "y": "İstinye · Menajerin", "q": "istinyeganyan.com",
   "p": [8, 2, 1], "banko": [8], "s": []}
Kuponcu-Namen erscheinen nur bei den besten Kuponcus (mit Bilanz). Die Seite ist verschlüsselt.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html as htmlmod
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import alte_daten, verschluesseln  # noqa: E402
from tr_aktuell import BAHNEN, tr_slug  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAUSE = 3.0
MAX_SEITEN = 50
ARCHIV_TAGE = 90
UA = "Mozilla/5.0 (compatible; Pferderennen-Statistik privat; 1 Seite/3s)"
AYLAR = ["ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos", "eylul", "ekim", "kasim", "aralik"]
TOP_KUPONCUS = 8          # so viele beste Kuponcus werden als eigene Yorumcular gezeigt
MIN_AYAK = 12             # Bilanz erst ab so vielen ausgewerteten Ayaks


class Grenze(Exception):
    pass


class Lader:
    """Höflicher Abruf: Pause je Host, Höchstzahl Seiten je Lauf."""

    def __init__(self, max_seiten: int = MAX_SEITEN):
        self.max, self.n, self.letzter = max_seiten, 0, {}

    def __call__(self, url: str) -> str:
        import requests
        if self.n >= self.max:
            raise Grenze(url)
        host = url.split("/")[2]
        warte = PAUSE - (time.time() - self.letzter.get(host, 0))
        if warte > 0:
            time.sleep(warte)
        self.n += 1
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9"}, timeout=30)
        self.letzter[host] = time.time()
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}: {url}")
        r.encoding = "utf-8"
        return r.text


def text_zeilen(html: str) -> list[str]:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>", "\n", t, flags=re.I)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    return [re.sub(r"\s+", " ", z).strip() for z in t.split("\n") if z.strip()]


def stadt_aus(text: str) -> str | None:
    s = tr_slug(text)
    for slug in BAHNEN:
        if re.search(r"(^|-)" + slug + r"(-|$)", s):
            return slug
    return None


def nummern(s: str) -> list[int]:
    out = []
    for x in re.findall(r"\d{1,2}", s):
        n = int(x)
        if 1 <= n <= 24 and n not in out:
            out.append(n)
    return out


def tipp(d, b, nr, y, q, p, banko=(), s=()) -> dict | None:
    p = [x for x in p if isinstance(x, int)]
    if not p or not nr:
        return None
    return {"d": d, "b": b, "nr": int(nr), "y": y, "q": q, "p": p, "banko": sorted(set(banko) & set(p) or set(banko)),
            "s": sorted(set(s))}


# ------------------------------------------------------------------ istinyeganyan.com
KURZ_RUBRIKEN = ("GAZETE BÜLTEN ORTALAMASI", "A TAKIMI", "GÜNCEL")
IST_NAME = {"GAZETE BÜLTEN ORTALAMASI": "Gazete bülten ortalaması", "A TAKIMI": "A Takımı", "GÜNCEL": "Güncel",
            "PUANLI BÜLTEN": "Puanlı bülten"}


def ist_rubrik_name(kopf: str) -> str:
    k = kopf.replace("’", "'")
    k = re.sub(r"\s*(ALTILI GANYAN TAHMİNİ|ALTILI GANYAN TAHMINI)\s*$", "", k).strip()
    if k in IST_NAME:
        return IST_NAME[k]
    k = re.sub(r"'?(NIN|NİN|NUN|NÜN|IN|İN|UN|ÜN)$", "", k)
    return tr_titel(k)


def tr_titel(s: str) -> str:
    """Türkische Großschrift richtig klein schreiben: 'ATLARIN DİLİNDEN' -> 'Atların Dilinden' (Python .title() macht aus İ 'i̇')."""
    def klein(t: str) -> str:
        return t.replace("I", "ı").replace("İ", "i").lower()
    return " ".join(w[:1] + klein(w[1:]) for w in s.split())


def ist_beitrag(html: str, datum: str, felder: dict[int, int] | None = None) -> list[dict]:
    """Einen Tagesbeitrag (eine Stadt) lesen. felder = {koşu: Starterzahl} zum Prüfen der Nummern (optional)."""
    z = text_zeilen(html)
    titel = next((x for x in z if re.search(r"ALTILI GANYAN TAHM", x) and re.match(r"^\d{1,2} ", x)), "")
    b = stadt_aus(titel)
    if not b:
        return []
    try:
        z = z[z.index(titel) + 1:]
    except ValueError:
        pass
    # Abschnitte: Überschrift bis "*****"
    abschn, aktuell = [], None
    for x in z:
        if re.match(r"^\*{5,}", x):
            aktuell = None
            continue
        kopf = x.replace("’", "'")
        if kopf in KURZ_RUBRIKEN or kopf == "PUANLI BÜLTEN" or re.search(r"ALTILI GANYAN TAHM[İI]N[İI]$", kopf):
            aktuell = [kopf, []]
            abschn.append(aktuell)
            continue
        if kopf.startswith("BAHİS OYUNLARI") or kopf.startswith("BAHIS OYUNLARI"):
            break
        if aktuell is not None:
            aktuell[1].append(x)
    q = "istinyeganyan.com"
    out: list[dict] = []
    # Altılı-Start aus den Zusammenfassungen der Rubriken ("3. Koşu: 1-7-2")
    starts = Counter()
    for kopf, zl in abschn:
        ks = [int(m.group(1)) for x in zl for m in [re.match(r"^(\d{1,2})\. Koşu\s*:", x)] if m]
        if ks:
            starts[min(ks)] += 1
    for kopf, zl in abschn:
        name = "İstinye · " + ist_rubrik_name(kopf)
        if kopf in KURZ_RUBRIKEN:
            reihen = [x for x in zl if re.fullmatch(r"[\d.,\s]+", x) and re.search(r"\d", x)]
            if not reihen:
                continue
            n_rennen = max(felder) if felder else None
            if n_rennen and len(reihen) == n_rennen:
                start = 1
            elif len(reihen) == 6:
                kand = [s for s, _ in starts.most_common()] or ([1] if not n_rennen else list(range(1, n_rennen - 4)))
                start = None
                for s in kand:
                    if not felder or all(max(nummern(r) or [0]) <= felder.get(s + i, 0) for i, r in enumerate(reihen)):
                        start = s
                        break
                if start is None:
                    continue
            else:
                continue
            for i, r in enumerate(reihen):
                t = tipp(datum, b, start + i, name, q, nummern(r), banko=nummern(r) if len(nummern(r)) == 1 else [])
                if t:
                    out.append(t)
        elif kopf == "PUANLI BÜLTEN":
            nr, top, banko, surpriz = None, defaultdict(list), [], defaultdict(list)
            for x in zl:
                m = re.search(r"(\d{1,2})\. KOŞU", x)
                if m and "Günün" not in x:
                    nr = int(m.group(1))
                    continue
                m = re.match(r"^(🥇|🥈|🥉)\s*(\d{1,2}) ", x)
                if m and nr:
                    top[nr].append(int(m.group(2)))
                if "Bankosu" in x:
                    for k, a in re.findall(r"(\d{1,2})\. Koşu (\d{1,2}) ", x):
                        banko.append((int(k), int(a)))
                if "Sürpriz" in x:
                    for k, a in re.findall(r"(\d{1,2})\. Koşu (\d{1,2}) ", x):
                        surpriz[int(k)].append(int(a))
            for k, p in top.items():
                p = p + [a for a in surpriz.get(k, []) if a not in p]
                t = tipp(datum, b, k, name, q, p, banko=[a for kk, a in banko if kk == k], s=surpriz.get(k, []))
                if t:
                    out.append(t)
        else:
            # Prosa-Rubrik: bevorzugt die Zusammenfassung "N. Koşu: a-b-c", sonst Namen mit (Nr) im Text
            zus = {}
            for x in zl:
                m = re.match(r"^(\d{1,2})\. Koşu\s*:\s*([\d\s\-–,.]+)$", x)
                if m:
                    zus[int(m.group(1))] = nummern(m.group(2))
            prosa, nr = defaultdict(list), None
            banko, surpriz = defaultdict(list), defaultdict(list)
            for x in zl:
                m = re.match(r"^(\d{1,2})\. Koşu\b(?!\s*:)", x)
                if m:
                    nr = int(m.group(1))
                    continue
                if nr is None or re.match(r"^\d{1,2}\. Koşu\s*:", x):
                    continue
                for a in re.findall(r"\((\d{1,2})\)", x):
                    if int(a) not in prosa[nr]:
                        prosa[nr].append(int(a))
                mb = re.match(r"^Banko .*?\((\d{1,2})\)", x)
                if mb:
                    banko[nr].append(int(mb.group(1)))
                if re.match(r"^Sürpriz\b", x):
                    surpriz[nr] += [int(a) for a in re.findall(r"\((\d{1,2})\)", x)]
            quelle = zus or prosa
            for k, p in quelle.items():
                bk = banko.get(k) or (p if len(p) == 1 else [])
                t = tipp(datum, b, k, name, q, p, banko=bk, s=surpriz.get(k, []))
                if t:
                    out.append(t)
    return out


def ist_beitraege(liste_html: str, datum: dt.date) -> list[str]:
    """Links der Tagesbeiträge eines Datums aus der Übersicht /ganyan/tahminler/."""
    tag = f"{datum.day}-{AYLAR[datum.month - 1]}"
    out = []
    for u in re.findall(r'href="(https://(?:www\.)?istinyeganyan\.com/[^"#?]+)"', liste_html):
        slug = tr_slug(re.sub(r"%cc%87", "", u.lower()).split("/")[-2] if u.endswith("/") else u.split("/")[-1])
        if slug.startswith(tag + "-") and "altili" in slug and u not in out:
            out.append(u)
    return out


# ------------------------------------------------------------------ bankocu.net
BK_H = {"istanbul": "ISTANBUL", "ankara": "ANKARA", "izmir": "IZMIR", "adana": "ADANA", "bursa": "BURSA",
        "kocaeli": "KOCAELI", "antalya": "ANTALYA", "elazig": "ELAZIG", "diyarbakir": "DIYARBAKIR", "sanliurfa": "SANLIURFA"}


def bk_kuponlar(html: str, datum: str) -> list[dict]:
    """BANKOCU-Kupon: erster Kupon je Koşu (der kleinste); Banko = einzelnes Pferd; Sürpriz aus der Begründung."""
    out, gesehen = {}, set()
    for blk in re.split(r'<div class="bilet-ayak', html)[1:]:
        m = re.search(r'href="program/([a-z]+)/(\d{4}-\d{2}-\d{2})/(\d{1,2})"', blk)
        if not m or m.group(2) != datum:
            continue
        b, nr = m.group(1), int(m.group(3))
        if b not in BAHNEN or (b, nr) in gesehen:
            continue
        atlar = blk.split('class="bilet-alt"')[0]
        p = [int(x) for x in re.findall(r'<span class="no[^"]*">\s*(\d{1,2})\s*</span>', atlar)]
        if p:
            gesehen.add((b, nr))
            out[(b, nr)] = tipp(datum, b, nr, "BANKOCU (Modell)", "bankocu.net", p, banko=p if len(p) == 1 else [])
    txt = " ".join(text_zeilen(html))
    for b_nr, t in out.items():
        pass
    # "Sürpriz adayı 2 As Tekkan" steht in der Begründung der Ayak ("1. ayak · 1. koşu ↗ ...")
    for m in re.finditer(r"(\d{1,2})\. ayak · (\d{1,2})\. koşu(.{0,600}?)(?=\d{1,2}\. ayak · |\Z)", txt):
        for a in re.findall(r"Sürpriz aday[ıi] (\d{1,2}) ", m.group(3)):
            for (b, nr), t in out.items():
                if nr == int(m.group(2)) and int(a) in t["p"] and int(a) not in t["s"]:
                    t["s"].append(int(a))
    return [t for t in out.values() if t]


# ------------------------------------------------------------------ yenibeygir.com Kupons
def yb_kupons(html: str) -> tuple[list[dict], int]:
    """Öffentliche Kupons einer Seite: [{u, alt, start, legs:[[nr,..], ...], durum}], Gesamtzahl laut Seite."""
    m = re.search(r"Gösterilen kupon sayısı:\s*<strong>(\d+)</strong>", html)
    gesamt = int(m.group(1)) if m else 0
    out = []
    for karte in re.split(r'<div class="popup-content yb-coupon-popup-card"', html)[1:]:
        u = re.search(r'class="yb-owner-name">\s*@?([^<]+?)\s*<', karte)
        titel = re.search(r'class="betpopup-title"[^>]*>([^<]+)<', karte)
        start = re.search(r'bet-detail-label">Koşu</span>\s*<span>(\d{1,2})</span>', karte)
        if not (u and start):
            continue
        legs = []
        for ay in re.split(r'<div class="race-details">', karte)[1:]:
            legs.append([int(x) for x in re.findall(r'<div class="race-detail[^"]*">\s*<span>\s*(\d{1,2})\s*-', ay)])
        alt = re.search(r"(\d)\. Alt", htmlmod.unescape(titel.group(1))) if titel else None
        durum = re.search(r'yb-badge[^"]*"[^>]*>([^<]+)<', karte)
        if legs and any(legs):
            out.append({"u": htmlmod.unescape(u.group(1)).strip(), "alt": int(alt.group(1)) if alt else 1,
                        "start": int(start.group(1)), "legs": legs, "durum": htmlmod.unescape(durum.group(1)).strip() if durum else ""})
    return out, gesamt


def kuponcu_wert(st: dict) -> float:
    """Treffer-Quote im Verhältnis zur Breite (geglättet): 1.0 = Durchschnitt, 2.0 = doppelt so gut wie Zufall."""
    return (st.get("h", 0) + 3.0) / (st.get("e", 0) + 3.0)


def masse(kupons: list[dict], d: str, b: str, bilanz: dict) -> dict:
    """{nr: {"n": Kupons, "c": {pferd: Anzahl}, "w": {pferd: Gewicht}, "wn": Summe Gewichte}}"""
    out: dict = {}
    for k in kupons:
        st = bilanz.get(k["u"])
        g = kuponcu_wert(st) if st and st.get("a", 0) >= MIN_AYAK else 1.0
        for i, leg in enumerate(k["legs"]):
            nr = k["start"] + i
            o = out.setdefault(str(nr), {"n": 0, "c": {}, "w": {}, "wn": 0.0})
            o["n"] += 1
            o["wn"] = round(o["wn"] + g, 3)
            for a in leg:
                o["c"][str(a)] = o["c"].get(str(a), 0) + 1
                o["w"][str(a)] = round(o["w"].get(str(a), 0) + g, 3)
    return out


# ------------------------------------------------------------------ Bilanz und Archiv
def sieger_karte(tr: dict) -> tuple[dict, dict]:
    """{(d, b, nr): siegernummer}, {(d, b, nr): starterzahl}"""
    sieg, feld = {}, {}
    for r in tr.get("rennen", []):
        b = r.get("b")
        if not r.get("nr") or not b:
            continue
        k = (r.get("d"), b, int(r["nr"]))
        lauf = [p for p in r.get("p", []) if p.get("st") != "nichtstarter"]
        feld[k] = len(lauf) or len(r.get("p", []))
        for p in r.get("p", []):
            if p.get("pl") == 1 and p.get("nr"):
                sieg[k] = int(p["nr"])
    return sieg, feld


def bilanz_buchen(bilanz: dict, kupons: list[dict], d: str, b: str, sieg: dict, feld: dict) -> int:
    """Kupons eines gelaufenen Tages in die Bilanz: a = Ayaks, h = Treffer, e = erwartete Treffer (Zufall)."""
    n = 0
    for k in kupons:
        st = bilanz.setdefault(k["u"], {"a": 0, "h": 0, "e": 0.0, "k": 0, "t": 0})
        alle = True
        for i, leg in enumerate(k["legs"]):
            key = (d, b, k["start"] + i)
            if key not in sieg:
                alle = False
                continue
            st["a"] += 1
            st["e"] = round(st["e"] + min(1.0, len(leg) / max(feld.get(key, 8), 1)), 3)
            if sieg[key] in leg:
                st["h"] += 1
                n += 1
            else:
                alle = False
        st["k"] += 1
        if alle:
            st["t"] += 1
    return n


# ------------------------------------------------------------------ Ablauf
# ------------------------------------------------------------------ ganyantime2.com (Yazar tahminleri)
def gt_url(datum: dt.date, b: str) -> str:
    return f"https://www.ganyantime2.com/{datum:%Y/%m}/{datum.day}-{AYLAR[datum.month - 1]}-{b}-yazar-tahminleri.html"


def gt_kupons(html: str, datum: str, b: str) -> list[dict]:
    """Je Autor (Initialen, z. B. "İ.U") die Altılı-Kupons: Spalte je Koşu, einzelnes Pferd = Banko.
    1. und 2. Altılı überschneiden sich (Koşu 3–6) – sammeln() legt doppelte Einträge zusammen."""
    out = []
    for blk in html.split('class="gt-yz-kupon')[1:]:
        m = re.search(r"<h3[^>]*>.*?<span>([^<]{1,20})</span>", blk, re.S)
        if not m:
            continue
        autor = htmlmod.unescape(m.group(1)).strip()
        for f in blk.split('class="gt-yz-fis"')[1:]:
            kopf = re.search(r'class="gt-yz-fis-bas">(.*?)</div>', f, re.S)
            koerper = re.search(r'class="gt-yz-fis-g">(.*?)<div class="gt-yz-fis-alt"', f, re.S)
            if not kopf or not koerper:
                continue
            nrn = [int(x) for x in re.findall(r"<span>(\d{1,2})\.", kopf.group(1))]
            spalten = re.findall(r"<div>((?:<b>\d{1,2}</b>)+)</div>", koerper.group(1))
            if not nrn or len(nrn) != len(spalten):
                continue          # Aufbau unerwartet -> lieber nichts als Falsches
            for nr, sp in zip(nrn, spalten):
                p = [int(x) for x in re.findall(r"<b>(\d{1,2})</b>", sp)]
                t = tipp(datum, b, nr, "GanyanTime · " + autor, "ganyantime2.com", p, banko=p if len(p) == 1 else [])
                if t:
                    out.append(t)
    return out


def sammeln(alt: dict, tr: dict, heute: dt.date, laden, felder_fn=None) -> dict:
    d0 = heute.isoformat()
    sieg, feld = sieger_karte(tr)
    tage = sorted({r["d"] for r in tr.get("rennen", []) if r.get("d")})
    bahnen_am = defaultdict(set)
    for r in tr.get("rennen", []):
        if r.get("b") in BAHNEN:
            bahnen_am[r["d"]].add(r["b"])
    grenze = (heute - dt.timedelta(days=ARCHIV_TAGE)).isoformat()
    tipps = [t for t in alt.get("tipps", []) if t["d"] >= grenze and t["d"] < d0]
    bilanz = dict(alt.get("bilanz", {}))
    gebucht = set(alt.get("gebucht", []))
    offen = {k: v for k, v in alt.get("offen", {}).items() if k.split("|")[0] >= grenze}  # Kupons, deren Ergebnis fehlt
    masse_alt = {k: v for k, v in alt.get("masse", {}).items() if k.split("|")[0] >= grenze}
    fehler, info = 0, []

    def feld_von(d, b):
        return {nr: n for (dd, bb, nr), n in feld.items() if dd == d and bb == b}

    neue = []
    # 1) istinyeganyan
    try:
        liste = laden("https://istinyeganyan.com/ganyan/tahminler/")
        for tag in (heute, heute + dt.timedelta(days=1)):
            for u in ist_beitraege(liste, tag):
                try:
                    h = laden(u)
                    b = stadt_aus(next((x for x in text_zeilen(h) if "ALTILI GANYAN TAHM" in x and re.match(r"^\d", x)), ""))
                    ts = ist_beitrag(h, tag.isoformat(), feld_von(tag.isoformat(), b) if b else None)
                    neue += ts
                    info.append(f"istinye {tag} {b}: {len(ts)} Tipps")
                except Grenze:
                    raise
                except Exception as e:
                    fehler += 1
                    print("  istinye Fehler:", u, e)
    except Grenze:
        print("Seitengrenze erreicht (istinye)")
    except Exception as e:
        fehler += 1
        print("istinye nicht erreichbar:", e)

    # 2) bankocu
    for tag in (heute, heute + dt.timedelta(days=1)):
        for b in sorted(bahnen_am.get(tag.isoformat(), set())):
            try:
                h = laden(f"https://bankocu.net/kuponlar.php?t={tag.isoformat()}&h={BK_H[b]}")
                ts = [t for t in bk_kuponlar(h, tag.isoformat()) if t["b"] == b]
                neue += ts
                info.append(f"bankocu {tag} {b}: {len(ts)} Tipps")
            except Grenze:
                break
            except Exception as e:
                fehler += 1
                print("  bankocu Fehler:", b, e)

    # 2b) ganyantime2 (Yazar tahminleri; fehlt der Beitrag noch -> 404, beim nächsten Lauf erneut)
    for tag in (heute, heute + dt.timedelta(days=1)):
        for b in sorted(bahnen_am.get(tag.isoformat(), set())):
            try:
                ts = gt_kupons(laden(gt_url(tag, b)), tag.isoformat(), b)
                neue += ts
                info.append(f"ganyantime {tag} {b}: {len(ts)} Tipps")
            except Grenze:
                break
            except Exception as e:
                print("  ganyantime:", b, tag, e)

    # 3) yenibeygir Kupons: erst gelaufene Tage für die Bilanz nachholen, dann heute/morgen
    def yb_tag(d: str, b: str, max_seiten: int = 3) -> list[dict]:
        dd = dt.date.fromisoformat(d).strftime("%d-%m-%Y")
        alle, skip = [], 0
        while True:
            pfad = f"https://yenibeygir.com/kuponlar/{dd}/{b}" + (f"/daha-fazla?skip={skip}" if skip else "")
            ks, gesamt = yb_kupons(laden(pfad))
            alle += ks
            skip += 50
            if not ks or len(ks) < 50 or skip >= (gesamt or 0) or skip // 50 >= max_seiten:
                return alle

    try:
        # offene Kupons (früher gesammelt) buchen, sobald die Ergebnisse da sind
        for key in list(offen):
            d, b = key.split("|")
            if any((d, b, nr) in sieg for nr in range(1, 13)) and d < d0:
                bilanz_buchen(bilanz, offen.pop(key), d, b, sieg, feld)
                gebucht.add(key)
        # Bilanz-Start: die letzten 3 Renntage (nur einmal je Tag/Bahn)
        for d in [t for t in tage if t < d0][-3:]:
            for b in sorted(bahnen_am[d]):
                key = f"{d}|{b}"
                if key in gebucht or not any((d, b, nr) in sieg for nr in range(1, 13)):
                    continue
                bilanz_buchen(bilanz, yb_tag(d, b, 2), d, b, sieg, feld)
                gebucht.add(key)
        for tag in (heute, heute + dt.timedelta(days=1)):
            d = tag.isoformat()
            for b in sorted(bahnen_am.get(d, set())):
                ks = yb_tag(d, b)
                if not ks:
                    continue
                offen[f"{d}|{b}"] = ks
                info.append(f"yenibeygir {d} {b}: {len(ks)} Kupons")
    except Grenze:
        print("Seitengrenze erreicht (yenibeygir) – Rest beim nächsten Lauf")
    except Exception as e:
        fehler += 1
        print("yenibeygir Fehler:", e)

    # Masse-% und beste Kuponcus
    besten = sorted([(u, s) for u, s in bilanz.items() if s.get("a", 0) >= MIN_AYAK],
                    key=lambda x: (-kuponcu_wert(x[1]), -x[1]["a"]))
    for key, ks in offen.items():
        d, b = key.split("|")
        masse_alt[key] = masse(ks, d, b, bilanz)
        top = {u for u, _ in besten[:TOP_KUPONCUS]}
        for k in ks:
            if k["u"] in top:
                for i, leg in enumerate(k["legs"]):
                    t = tipp(d, b, k["start"] + i, "Kuponcu @" + k["u"], "yenibeygir.com", leg, banko=leg if len(leg) == 1 else [])
                    if t:
                        neue.append(t)
    # neue Tipps ersetzen alte desselben Tages/Yorumcus
    ersetzt = {(t["d"], t["b"], t["y"]) for t in neue}
    tipps = [t for t in alt.get("tipps", []) if t["d"] >= grenze and (t["d"], t["b"], t["y"]) not in ersetzt] + neue
    # doppelte Einträge (gleicher Kuponcu, zwei Kupons, gleiches Rennen) zusammenlegen
    zus = {}
    for t in tipps:
        k = (t["d"], t["b"], t["nr"], t["y"])
        if k in zus:
            z = zus[k]
            z["p"] += [a for a in t["p"] if a not in z["p"]]
            z["banko"] = sorted(set(z["banko"]) & set(t["banko"]))
            z["s"] = sorted(set(z["s"]) | set(t["s"]))
        else:
            zus[k] = dict(t)
    tipps = sorted(zus.values(), key=lambda t: (t["d"], t["b"], t["nr"], t["y"]))
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "tipps": tipps,
            "masse": masse_alt, "offen": offen, "bilanz": bilanz, "gebucht": sorted(gebucht),
            "besten": [{"u": u, "a": s["a"], "h": s["h"], "e": s["e"], "k": s["k"], "t": s["t"],
                        "wert": round(kuponcu_wert(s), 2)} for u, s in besten[:20]],
            "info": info, "fehler": fehler, "seiten": laden.n}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "YORUM" / "aktuell.json"))
    ap.add_argument("--bin", default=None, help="verschlüsselte Ausgabe (braucht SEITEN_CODE)")
    ap.add_argument("--tr", default=None, help="Rennen Türkei (tr.bin verschlüsselt oder aktuell.json)")
    ap.add_argument("--max", type=int, default=MAX_SEITEN)
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – nichts geschrieben.")
        return 0
    tr_pfad = Path(a.tr) if a.tr else ROOT / "daten" / "TR_AKTUELL" / "aktuell.json"
    tr = alte_daten(tr_pfad if tr_pfad.suffix == ".json" else Path("-"), tr_pfad if tr_pfad.suffix == ".bin" else None, code)
    if not tr.get("rennen"):
        print("Keine Türkei-Rennen gefunden:", tr_pfad)
        return 1
    try:
        import zoneinfo
        heute = dt.datetime.now(zoneinfo.ZoneInfo("Europe/Istanbul")).date()
    except Exception:
        heute = (dt.datetime.utcnow() + dt.timedelta(hours=3)).date()
    alt = alte_daten(pfad_json, pfad_bin, code)
    daten = sammeln(alt, tr, heute, Lader(a.max))
    for z in daten["info"]:
        print(" ", z)
    heute_t = [t for t in daten["tipps"] if t["d"] >= heute.isoformat()]
    print(f"Fertig: {len(heute_t)} Tipps heute/morgen von {len({t['y'] for t in heute_t})} Yorumcular, "
          f"{len(daten['besten'])} Kuponcus mit Bilanz, {daten['seiten']} Seiten, {daten['fehler']} Fehler")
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
