"""Virtuelle Wetten (nur Spielgeld, kein echtes Geld) und ihre Auswertung.

  python scripts/wetten.py rueck            # rückwirkend über das ganze Archiv -> online/inhalt/wetten_rueck.bin
  python scripts/wetten.py live             # neue Tipps VOR dem Rennen festschreiben + Ergebnisse auswerten
  python scripts/wetten.py faellig --bin    # welche Renntage liegen gerade im Festschreib-Fenster? (-> GITHUB_OUTPUT)
                                            #   -> online/inhalt/wetten_live.bin + tipps/siegel.csv

Regeln (Boylu): je Land die beliebtesten Wettarten, höchstens 2 verschiedene Wettarten je Renntag und Stadt.
  Türkei:      6'lı Ganyan (Altılı): 3 Kupons je Renntag/Stadt auf die 1. Altılı (Einsatz < 1.000, < 5.000 und < 7.500 TL),
               Birim 1,25 TL (Diyarbakır, Elazığ, Şanlıurfa 1 TL), mindestens 20 TL.
               Ab Modell v3: Altılı-Kupons mischen Modell (15 %) und AGF (85 %), sobald die AGF für alle 6 Ayaks
               da ist. AGF = Anteil der Altılı-Einsätze je Pferd; der Pool der 1. Altılı schließt mit dem Start der
               1. Koşu, die Tipps werden mindestens 20 min vorher festgeschrieben. Ohne AGF: nur das Modell.
               İkili (sırasız): je Koşu 1 Kombination, 100 TL.
  Deutschland: Zweierwette und Dreierwette, je Rennen 1 Kombination zu 10 €.
  Hongkong:    Win (Sieg) und Quinella (erste zwei, Reihenfolge egal), je Rennen 1 Tipp zu HK$10.
               (Keine offizielle Aufschlüsselung nach Wettart; Win/Place/Quinella sind zusammen der Hauptteil des Umsatzes.)

Ehrlichkeit:
  - Tipps nutzen das Modell (seite/app.js bewerte, hier scripts/modell.py) mit Läufen VOR dem Renntag.
    İkili/DE/HK: ohne Markt. Altılı: zusätzlich die AGF, aber nur so, wie sie beim Festschreiben (vor dem
    1. Rennen) auf der Seite steht. Rückwirkend steht nur die End-AGF zur Verfügung (kurz vor dem Start ist sie
    fast gleich, aber nicht genau) – die Rückprüfung der Altılı ist dadurch etwas zu optimistisch.
  - Auszahlungen sind die echten: TR von yenibeygir.com (6'lı je Kolon = Tevzi/bilen, İkili je 1 TL),
    DE "Quoten zu 1 €" von deutscher-galopp.de, HK Toto-Dividenden von racing.hkjc.com (je HK$1 umgerechnet). Fehlt eine Quote, zählt nur Treffer/kein Treffer, nie ein Betrag.
  - Festschreiben (ab 22.12.2026): je Stadt frühestens 2 h und spätestens 20 min vor ihrem 1. Rennen, für alle Länder und
    Wettarten. Türkei: zwischen 2 h und 90 min vorher wird noch auf die AGF gewartet.
  - Live-Tipps werden einmal festgeschrieben und nie geändert; tipps/siegel.csv (öffentlich, bei GitHub mit
    Zeitstempel) enthält je Renntag den SHA-256 der Tipps. tjk.org wird nie abgerufen.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import entschluesseln, verschluesseln  # noqa: E402
from modell import Modell, p_dreier_sirali, p_paar_sirali, p_paar_sirasiz, STANDARD, MODELL_VERSION, MODELL_VERSIONEN  # noqa: E402
import tr_daten  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RUECK_BIN = ROOT / "online" / "inhalt" / "wetten_rueck.bin"
LIVE_BIN = ROOT / "online" / "inhalt" / "wetten_live.bin"
RUECK_JSON = ROOT / "daten" / "TR_AKTUELL" / "wetten_rueck.json"   # nur PC
LIVE_JSON = ROOT / "daten" / "TR_AKTUELL" / "wetten_live.json"     # nur PC (ohne Code)
SIEGEL = ROOT / "tipps" / "siegel.csv"

LIVE_START = "2026-12-19"
BIRIM = {"diyarbakir": 1.0, "elazig": 1.0, "sanliurfa": 1.0}
BIRIM_STANDARD = 1.25
ALTILI_BUDGETS = (1000, 5000, 7500)  # Einsatz jeweils KLEINER als dieser Betrag
ALTILI_ALPHA = 50                   # Altılı: Anteil Modell in % (Rest AGF), seit 20.12.2026 für alle drei Kupons gleich (Test).
                                    #   50/50 nimmt Pferde mit, die das Modell höher sieht als die Masse (Außenseiter).
                                    #   Rückprüfung 721 Renntage (50/50 gegenüber 15/85):
                                    #   < 1.000 TL (mit Schwelle): −111.867 TL statt −137.366 TL
                                    #   < 5.000 TL: −2.226.843 TL statt −1.858.104 TL, 6/6 25,1 % statt 32,2 %
                                    #   < 7.500 TL: −1.165.573 TL, 6/6 30,2 %, getragen von Şanlıurfa 02.12.2026 und Kocaeli 16.07.2026
ALTILI_ALPHA_JE: dict[int, int] = {}  # Ausnahmen je Budget (z. B. {5000: 15}); leer = alle Kupons gleich
ALTILI_MIN_TREFFER = {1000: 0.10}   # kleiner Kupon nur, wenn seine Trefferchance (mit AGF, 50/50) mindestens 10 % ist (= Median):
                                    #   schwächere Hälfte verlor rückwirkend 65 %, stärkere 33 % (Test ab 09/26: 8 %)
IKILI_ALPHA = 50                    # İkili: Modell 50 % + AGF 50 %, wenn die AGF da ist (Test, wie die Altılı-Kupons).
                                    #   5.210 Koşular: nur Modell −35,9 %, 15/85 −26,6 %, 50/50 −27,1 % (Treffer 14,5 %, 7 Treffer ≥ 2.000 TL);
                                    #   Test ab 09/26: 15/85 −23,0 %, 50/50 −35,3 %
AGF_ANTEIL = 0.8                    # AGF gilt als vorhanden, wenn mindestens 80 % der Starter jedes Ayaks eine haben
AGF_WARTEN_MIN = 90                 # TR: bis 90 min vor dem 1. Rennen auf die AGF warten, danach ohne AGF festschreiben
MIN_KUPON = 20.0
IKILI_EINSATZ = 100
DE_EINSATZ = 10
HK_EINSATZ = 10
VORLAUF_MIN = 20                    # Tipps spätestens 20 min vor dem 1. Rennen des Tages festschreiben
FENSTER_MIN = 120                   # ab 22.12.2026: Tipps frühestens 2 h vor dem 1. Rennen der Stadt festschreiben (alle Länder,
                                    #   alle Wettarten) -> aktuelle AGF, Startboxen und Nichtstarter sind dann bekannt.
FENSTER_AB = "2026-12-22"           # Renntage davor: alte Regel (ab dem Vortag), schon Festgeschriebenes bleibt unverändert
ZONE = {"tr": "Europe/Istanbul", "de": "Europe/Berlin", "hk": "Asia/Hong_Kong"}
VERSION = 1


# ------------------------------------------------------------------ Hilfen
def birim(bahn: str) -> float:
    return BIRIM.get(bahn, BIRIM_STANDARD)


def feld(r: dict) -> list[dict]:
    return [p for p in r["p"] if p.get("st") != "nichtstarter"]


def sieger_nrs(r: dict) -> list[int]:
    return sorted(p["nr"] for p in r["p"] if p.get("pl") == 1 and p.get("nr") is not None)


def einlauf(r: dict, k: int) -> list[int | None]:
    out = []
    for pl in range(1, k + 1):
        x = [p["nr"] for p in r["p"] if p.get("pl") == pl]
        out.append(x[0] if len(x) == 1 else None)
    return out


def _seiten(c: str) -> list[set[int]]:
    out = []
    for teil in c.split("/"):
        out.append({int(x) for x in re.findall(r"\d+", teil)})
    return out


def jetzt_in(zone: str) -> dt.datetime:
    import zoneinfo
    return dt.datetime.now(zoneinfo.ZoneInfo(zone)).replace(tzinfo=None)


def utc_jetzt() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


# ------------------------------------------------------------------ Tipps
def wahrscheinlichkeiten(m: Modell, r: dict, alpha: float = 100) -> list[tuple[int, float]]:
    res = m.bewerte(r, alpha=alpha)
    out = [(x["p"]["nr"], x["pSieg"]) for x in res if x["p"].get("nr") is not None]
    return sorted(out, key=lambda t: -t[1])


def ikili_tipp(probs: list[tuple[int, float]]):
    if len(probs) < 2:
        return None
    top = probs[:6]
    p = [x[1] for x in top]
    best = max(itertools.combinations(range(len(top)), 2), key=lambda ij: p_paar_sirasiz(p, *ij))
    return sorted([top[best[0]][0], top[best[1]][0]]), p_paar_sirasiz(p, *best)


def zweier_tipp(probs):
    if len(probs) < 2:
        return None
    top = probs[:6]; p = [x[1] for x in top]
    best = max(itertools.permutations(range(len(top)), 2), key=lambda ij: p_paar_sirali(p, *ij))
    return [top[i][0] for i in best], p_paar_sirali(p, *best)


def dreier_tipp(probs):
    if len(probs) < 3:
        return None
    top = probs[:6]; p = [x[1] for x in top]
    best = max(itertools.permutations(range(len(top)), 3), key=lambda t: p_dreier_sirali(p, *t))
    return [top[i][0] for i in best], p_dreier_sirali(p, *best)


def altili_kupon(beine: list[list[tuple[int, float]]], b: float, budget: float):
    """Genau: von allen Aufteilungen (Pferde je Ayak, immer die wahrscheinlichsten zuerst), deren Einsatz unter
    dem Budget bleibt, die mit der höchsten Trefferchance (Produkt der Ayak-Chancen). Klare Favoriten bleiben
    Banko, offene Ayaks bekommen mehr Pferde. (Bis v2: gierig, ein Pferd nach dem anderen – trifft bei gleichem
    Einsatz etwas seltener.)"""
    max_kolon = int((budget - 1e-9) // b)
    kum = []
    for bein in beine:
        c = [0.0]
        for x in bein:
            c.append(c[-1] + x[1])
        kum.append(c)
    best = {"w": -1.0, "n": [1] * len(beine)}
    n = [1] * len(beine)

    def suche(i: int, prod: int, w: float) -> None:
        if i == len(beine):
            if w > best["w"] + 1e-15:
                best["w"], best["n"] = w, n.copy()
            return
        for k in range(1, len(beine[i]) + 1):
            if prod * k > max_kolon:
                break
            n[i] = k
            suche(i + 1, prod * k, w * kum[i][k])
        n[i] = 1

    suche(0, 1, 1.0)
    n = best["n"]
    s = [kum[i][k] for i, k in enumerate(n)]
    kolon = math.prod(n)
    einsatz = round(b * kolon, 2)
    if einsatz < MIN_KUPON:  # sehr klare Tage: mehrfach spielen (Misli), bis 20 TL erreicht sind
        misli = math.ceil(MIN_KUPON / einsatz)
    else:
        misli = 1
    return {"sel": [[x[0] for x in bein[:k]] for bein, k in zip(beine, n)], "kolon": kolon, "misli": misli,
            "birim": b, "e": round(einsatz * misli, 2), "ph": round(math.prod(s), 6)}


def altili_beine(tag: list[dict]) -> list[dict] | None:
    """Die 6 Koşular der 1. Altılı (bei nur einer Altılı: die einzige). Regel aus dem Jahresarchiv
    (1.305 Altılı geprüft): ab 8 Koşular ist die 1. Altılı Koşu 1–6, sonst sind es die letzten 6."""
    l = sorted(tag, key=lambda r: r.get("nr") or 0)
    nrs = [r.get("nr") for r in l]
    if len(l) < 6 or nrs != list(range(1, len(l) + 1)):
        return None
    return l[:6] if len(l) >= 8 else l[-6:]


# ------------------------------------------------------------------ Auswertung
def ikili_auswerten(w: dict, r: dict | None) -> None:
    if not r or not r.get("erg"):
        w["st"] = "offen"; return
    a, b = w["tip"]
    zeilen = [x for x in (r.get("bs") or []) if x[0] == "İKİLİ"]
    w["einl"] = einlauf(r, 2)
    if not zeilen:
        w["st"] = "ungueltig"; w["aus"] = None; return  # İkili wurde in diesem Rennen nicht angeboten
    aus, quote = 0.0, None
    for z in zeilen:
        s = _seiten(z[1])
        if len(s) == 2 and ((a in s[0] and b in s[1]) or (a in s[1] and b in s[0])):
            aus += z[2] * w["e"]; quote = z[2]
    w["q"] = quote if quote is not None else zeilen[0][2]
    w["aus"] = round(aus, 2)
    w["st"] = "gewonnen" if aus > 0 else "verloren"


def altili_auswerten(w: dict, rennen: dict) -> None:
    legs = [rennen.get(rid) for rid in w["legs"]]
    if any(r is None or not r.get("erg") for r in legs):
        w["st"] = "offen"; return
    letzte = legs[-1]
    zeilen = [z for z in (letzte.get("bs") or []) if "6'LI" in z[0] and not z[0].startswith("2.")]
    # Treffer je Ayak nach dem echten Einlauf (Sieger); die offizielle Kombination zählt zusätzlich
    # (dort stehen auch Nichtstarter, die durch den Favoriten ersetzt wurden, und Eküri-Pferde)
    beine = 0
    for sel, r, i in zip(w["sel"], legs, range(6)):
        ok = set(sel) & set(sieger_nrs(r))
        if not ok and zeilen:
            ok = set(sel) & _seiten(zeilen[0][1])[i]
        beine += 1 if ok else 0
    w["beine"] = beine
    if not zeilen:
        w["st"] = "ungueltig"; w["aus"] = None; return
    aus, quote, bilen = 0.0, None, None
    for z in zeilen:
        s = _seiten(z[1])
        if len(s) != 6:
            continue
        kolonlar = math.prod(len(set(sel) & s[i]) for i, sel in enumerate(w["sel"]))
        if kolonlar:
            aus += z[2] * kolonlar * w.get("misli", 1)
            quote = z[2]; bilen = z[4] if len(z) > 4 else None
    w["q"] = quote if quote is not None else zeilen[0][2]
    w["bilen"] = bilen if bilen is not None else (zeilen[0][4] if len(zeilen[0]) > 4 else None)
    w["aus"] = round(aus, 2)
    w["st"] = "gewonnen" if aus > 0 else "verloren"


def de_auswerten(w: dict, r: dict | None) -> None:
    if not r or not r.get("erg"):
        w["st"] = "offen"; return
    k = 2 if w["t"] == "zweier" else 3
    e = einlauf(r, k)
    w["einl"] = e
    treffer = e == w["tip"]
    q = (r.get("quoten") or {}).get(w["t"])
    w["q"] = q
    if q is None:
        w["aus"] = None
        w["st"] = "treffer_ohne_quote" if treffer else "verloren"
        return
    w["aus"] = round(q * w["e"], 2) if treffer else 0.0
    w["st"] = "gewonnen" if treffer else "verloren"


# ------------------------------------------------------------------ Merkmale für "Selbst verbessern"
def merkmale(r: dict) -> dict:
    n = len(feld(r))
    return {"n": n, "boden": r.get("boden") or "?", "dist": r.get("dist"), "kat": kategorie(r.get("kat"))}


def kategorie(k: str | None) -> str:
    """'ŞARTLI 5/DHÖW, 3 Yaşlı Araplar' -> 'Şartlı'; 'KV-8 (EFES KOŞUSU)' -> 'KV'; 'G 3 (…)' -> 'Grup'."""
    k = re.sub(r"\([^)]*\)?", " ", (k or "").split(",")[0].split("/")[0])
    k = re.sub(r"[\d\-]+", " ", k)
    k = re.sub(r"\s+", " ", k).strip()
    t = k.replace("İ", "I").replace("Ş", "S").upper()
    if not t:
        return "?"
    for muster, name in (("MAIDEN", "Maiden"), ("SARTLI", "Şartlı"), ("SATIS", "Satış"), ("KV HANDIKAP", "KV Handikap"),
                         ("HANDIKAP", "Handikap"), ("KV", "KV"), ("AUSGLEICH", "Ausgleich"), ("ALTERSGEWICHT", "Altersgewicht"),
                         ("LISTEN", "Listenrennen")):
        if t.startswith(muster):
            return name
    if re.match(r"^(G|GR|GRUP|GRUPPE)\b", t):
        return "Grup / Gruppe"
    return k[:20]


# ------------------------------------------------------------------ Tipps eines Renntags (eine Stadt)
def agf_da(r: dict) -> bool:
    f = feld(r)
    return bool(f) and sum(1 for p in f if p.get("agf") is not None) >= AGF_ANTEIL * len(f)


EINSTELLUNG = ROOT / "tipps" / "einstellung.json"  # vom Besitzer festgelegt: {"altili_modell": 50, "ikili_modell": 50}


def _einstellung_laden() -> None:
    """Modell-Anteil (0-100 %, Rest AGF) für die virtuellen Wetten aus tipps/einstellung.json.
    Gilt nur für neu festgeschriebene Tipps; jeder Tipp speichert sein eigenes Verhältnis ("alpha")."""
    global ALTILI_ALPHA, IKILI_ALPHA
    try:
        e = json.loads(EINSTELLUNG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    def wert(k, alt):
        v = e.get(k)
        return alt if not isinstance(v, (int, float)) or isinstance(v, bool) else int(max(0, min(100, round(v))))
    ALTILI_ALPHA = wert("altili_modell", ALTILI_ALPHA)
    IKILI_ALPHA = wert("ikili_modell", IKILI_ALPHA)


_einstellung_laden()


def tipps_tr(m: Modell, tag: list[dict]) -> list[dict]:
    wetten = []
    probs = {r["id"]: wahrscheinlichkeiten(m, r) for r in tag}
    beine = altili_beine(tag)
    if beine and all(len(probs[r["id"]]) >= 1 for r in beine):
        b = beine[0]["b"]
        mit_agf = all(agf_da(r) for r in beine)
        aprobs = {r["id"]: wahrscheinlichkeiten(m, r, ALTILI_ALPHA) for r in beine} if mit_agf else probs
        for budget in ALTILI_BUDGETS:
            alpha = ALTILI_ALPHA_JE.get(budget, ALTILI_ALPHA)
            if mit_agf and alpha != ALTILI_ALPHA:
                kprobs = {r["id"]: wahrscheinlichkeiten(m, r, alpha) for r in beine}
            else:
                kprobs = aprobs
            k = altili_kupon([kprobs[r["id"]] for r in beine], birim(b), budget)
            if mit_agf and k["ph"] < ALTILI_MIN_TREFFER.get(budget, 0):
                continue  # offener Tag: dieser Kupon wäre zu dünn -> nicht spielen
            wetten.append({"t": "altili", "l": "tr", "d": beine[0]["d"], "b": b, "budget": budget,
                           "legs": [r["id"] for r in beine], "nrs": [r["nr"] for r in beine],
                           "agf": mit_agf, "alpha": alpha if mit_agf else 100, **k})
    for r in sorted(tag, key=lambda r: r.get("nr") or 0):
        mit_agf = agf_da(r)
        t = ikili_tipp(wahrscheinlichkeiten(m, r, IKILI_ALPHA) if mit_agf else probs[r["id"]])
        if not t:
            continue
        wetten.append({"t": "ikili", "l": "tr", "d": r["d"], "b": r["b"], "rid": r["id"], "nr": r.get("nr"), "z": r.get("z"),
                       "tip": t[0], "p": round(t[1], 4), "e": IKILI_EINSATZ, "agf": mit_agf, **merkmale(r)})
    return wetten


def tipps_de(m: Modell, tag: list[dict]) -> list[dict]:
    wetten = []
    for r in sorted(tag, key=lambda r: r.get("nr") or 0):
        probs = wahrscheinlichkeiten(m, r)
        for art, f in (("zweier", zweier_tipp), ("dreier", dreier_tipp)):
            t = f(probs)
            if t:
                wetten.append({"t": art, "l": "de", "d": r["d"], "b": r["b"], "rid": r["id"], "nr": r.get("nr"), "z": r.get("z"),
                               "tip": t[0], "p": round(t[1], 4), "e": DE_EINSATZ, **merkmale(r)})
    return wetten


def tipps_hk(m: Modell, tag: list[dict]) -> list[dict]:
    wetten = []
    for r in sorted(tag, key=lambda r: r.get("nr") or 0):
        probs = wahrscheinlichkeiten(m, r)
        if probs:
            wetten.append({"t": "sieg", "l": "hk", "d": r["d"], "b": r["b"], "rid": r["id"], "nr": r.get("nr"), "z": r.get("z"),
                           "tip": [probs[0][0]], "p": round(probs[0][1], 4), "e": HK_EINSATZ, **merkmale(r)})
        t = ikili_tipp(probs)
        if t:
            wetten.append({"t": "quinella", "l": "hk", "d": r["d"], "b": r["b"], "rid": r["id"], "nr": r.get("nr"), "z": r.get("z"),
                           "tip": t[0], "p": round(t[1], 4), "e": HK_EINSATZ, **merkmale(r)})
    return wetten


def hk_auswerten(w: dict, r: dict | None) -> None:
    """Win: getipptes Pferd in einer WIN-Zeile (bei totem Rennen mehrere). Quinella: gleiche zwei Nummern.
    Quoten je HK$1 (aus den HKJC-Dividenden je HK$10)."""
    if not r or not r.get("erg"):
        w["st"] = "offen"; return
    w["einl"] = einlauf(r, 2)
    zeilen = (r.get("quoten") or {}).get(w["t"]) or []
    tip = set(w["tip"])
    if w["t"] == "sieg":
        treffer_zeilen = [z for z in zeilen if set(_seiten(z[0])[0]) == tip]
        treffer = bool(treffer_zeilen) or (not zeilen and w["tip"][0] in sieger_nrs(r))
    else:
        treffer_zeilen = [z for z in zeilen if _seiten(z[0])[0] == tip]
        treffer = bool(treffer_zeilen) or (not zeilen and set(x for x in w["einl"] if x) == tip and None not in w["einl"])
    if not zeilen:
        w["q"] = None; w["aus"] = None
        w["st"] = "treffer_ohne_quote" if treffer else "verloren"
        return
    w["q"] = treffer_zeilen[0][1] if treffer_zeilen else zeilen[0][1]
    w["aus"] = round(sum(z[1] for z in treffer_zeilen) * w["e"], 2) if treffer else 0.0
    w["st"] = "gewonnen" if treffer else "verloren"


def auswerten(wetten: list[dict], rennen: dict) -> None:
    for w in wetten:
        if w["t"] == "ikili":
            ikili_auswerten(w, rennen.get(w["rid"]))
        elif w["t"] == "altili":
            altili_auswerten(w, rennen)
        elif w["t"] in ("sieg", "quinella"):
            hk_auswerten(w, rennen.get(w["rid"]))
        else:
            de_auswerten(w, rennen.get(w["rid"]))


# ------------------------------------------------------------------ Deutschland ins Modell-Format (wie app.js deMischen)
def _pkey(n) -> str:
    n = re.sub(r"^Am\.\s*", "", str(n or ""), flags=re.I)
    n = re.sub(r"\s+(Jr\.?|AP|APR)$", "", n, flags=re.I).strip()
    n = n.replace("i", "İ").replace("ı", "I").upper()
    if not n:
        return ""
    t = [x for x in re.split(r"[.\s]+", n) if x]
    return n[0] + "." + t[-1]


def _slug_de(s) -> str:
    s = str(s or "").lower()
    s = re.sub(r"\s*\([a-z]{2,3}\)\s*$", "", s)
    s = s.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def de_umwandeln(E: dict, land: str = "de") -> list[dict]:
    out = []
    for r in E.get("rennen", []):
        pf = []
        for p in r.get("p", []):
            o = {"id": land + "-" + _slug_de(p.get("n")), "n": p.get("n"), "nr": p.get("nr"), "box": p.get("box"), "kg": p.get("kg"),
                 "j": _pkey(p.get("j")), "t": _pkey(p.get("t")), "hp": p.get("gag") or p.get("rtg"), "gy": p.get("q"), "pl": p.get("pl"),
                 "zs": p.get("zs") if land != "de" else None}
            if p.get("st") and not p.get("pl"):
                o["st"] = "nichtstarter"
            pf.append({k: v for k, v in o.items() if v not in (None, "")})
        out.append({"id": r["id"], "land": land, "d": r.get("d"), "b": land + "-" + (r.get("b") or _slug_de(r.get("bahn"))),
                    "bn": r.get("bahn"), "z": r.get("z"), "nr": r.get("nr"), "kat": r.get("kat"), "name": r.get("name"), "dist": r.get("dist"),
                    "boden": r.get("boden"), "erg": 1 if r.get("erg") else 0, "quoten": r.get("quoten"), "p": pf})
    out.sort(key=lambda r: (r.get("d") or "") + r["b"] + (r.get("z") or ""))
    return out


# ------------------------------------------------------------------ Grundquote nur aus der Vergangenheit
class Grundquote:
    """BASIS_SIEG (Ø Siegchance je Starter) nur aus Rennen vor dem Tag – app.js nimmt alle Rennen,
    für die Rückprüfung wäre das ein (winziger) Blick in die Zukunft."""

    def __init__(self, rennen):
        pro = defaultdict(lambda: [0, 0])
        for r in rennen:
            if r.get("erg"):
                pro[r["d"]][0] += 1; pro[r["d"]][1] += len(feld(r))
        self.tage = sorted(pro)
        self.kum = []
        s = n = 0
        for d in self.tage:
            self.kum.append((s, n)); s += pro[d][0]; n += pro[d][1]
        self.ende = (s, n)

    def vor(self, d):
        import bisect
        i = bisect.bisect_left(self.tage, d)
        s, n = self.kum[i] if i < len(self.kum) else self.ende
        return s / n if n else 0.1


def gruppen(rennen: list[dict]):
    g = defaultdict(list)
    for r in rennen:
        g[(r["d"], r["b"])].append(r)
    return g


# ------------------------------------------------------------------ Rückwirkend
def rueckwirkend(tr: list[dict], de: list[dict], cfg: dict | None = None, bis: str = LIVE_START, hk: list[dict] | None = None) -> list[dict]:
    wetten = []
    for land, rennen, f in (("tr", tr, tipps_tr), ("de", de, tipps_de), ("hk", hk or [], tipps_hk)):
        m = Modell(rennen, cfg)
        gq = Grundquote(rennen)
        idx = {r["id"]: r for r in rennen}
        for (d, b), tag in sorted(gruppen(rennen).items()):
            if d >= bis or not all(r.get("erg") for r in tag):
                continue
            m.basis_sieg = gq.vor(d)
            neu = f(m, tag)
            for w in neu:
                w["mv"] = MODELL_VERSION if cfg is None else "test"
            auswerten(neu, idx)
            wetten += neu
    return wetten


def verbessern(tr: list[dict], grenze: str = "2026-09-01") -> dict:
    """Welche Einstellungen wären rückblickend besser gewesen? Gemessen an der Log-Loss des Siegers
    (kleiner = besser) – getrennt: Training (vor grenze) und Test (ab grenze). Nur was im Training UND im Test
    besser ist, ist ein Hinweis; alles andere ist wahrscheinlich Zufall (Überanpassung)."""
    m = Modell(tr)
    gq = Grundquote(tr)
    rennen = [r for r in tr if r.get("erg") and r["d"] < LIVE_START and sieger_nrs(r) and len(feld(r)) >= 2]
    alt = MODELL_VERSIONEN[0]["cfg"]
    varianten = [("Standard", {}), ("Modell v1 (bis 18.12.2026)", {k: v for k, v in alt.items() if STANDARD.get(k) != v})]
    for t in (6, 8, 12, 14):
        varianten.append((f"Streuung (tau) {t}", {"tau": t}))
    for k, name in (("wForm", "Form"), ("wBox", "Startbox"), ("wSpeed", "Speed"), ("wBoden", "Boden & Distanz"),
                    ("wPers", "Jockey & Trainer"), ("wGew", "Gewicht & HP")):
        varianten.append((f"{name} ×2", {k: STANDARD[k] * 2}))
        varianten.append((f"{name} = 0", {k: 0}))
    out = []
    for name, aend in varianten:
        m.cfg = dict(STANDARD, **aend)
        werte = {"train": [0.0, 0, 0], "test": [0.0, 0, 0]}
        for r in rennen:
            m.basis_sieg = gq.vor(r["d"])
            res = m.bewerte(r, alpha=100)
            s = set(sieger_nrs(r))
            ps = [x["pSieg"] for x in res if x["p"].get("nr") in s]
            if not ps:
                continue
            top = max(res, key=lambda x: x["pSieg"])
            w = werte["train" if r["d"] < grenze else "test"]
            w[0] += -math.log(max(max(ps), 1e-4)); w[1] += 1; w[2] += 1 if top["p"].get("nr") in s else 0
        out.append({"name": name, "aend": aend,
                    "train_ll": round(werte["train"][0] / max(1, werte["train"][1]), 4), "train_n": werte["train"][1],
                    "train_top": round(werte["train"][2] / max(1, werte["train"][1]), 4),
                    "test_ll": round(werte["test"][0] / max(1, werte["test"][1]), 4), "test_n": werte["test"][1],
                    "test_top": round(werte["test"][2] / max(1, werte["test"][1]), 4)})
    m.cfg = dict(STANDARD)
    # Markt zum Vergleich (Schlussquote, live NICHT erreichbar): wie gut wäre der Favorit?
    fav = {"train": [0.0, 0, 0], "test": [0.0, 0, 0]}
    for r in rennen:
        f = [p for p in feld(r) if p.get("gy")]
        if len(f) < 2:
            continue
        inv = {p["nr"]: 1 / p["gy"] for p in f}
        si = sum(inv.values())
        s = set(sieger_nrs(r))
        ps = [inv[n] / si for n in s if n in inv]
        if not ps:
            continue
        w = fav["train" if r["d"] < grenze else "test"]
        w[0] += -math.log(max(max(ps), 1e-4)); w[1] += 1
        w[2] += 1 if min(f, key=lambda p: p["gy"])["nr"] in s else 0
    return {"grenze": grenze, "varianten": out,
            "markt": {k: {"ll": round(v[0] / max(1, v[1]), 4), "top": round(v[2] / max(1, v[1]), 4), "n": v[1]} for k, v in fav.items()}}


# ------------------------------------------------------------------ Live
def start_dt(r: dict, land: str) -> dt.datetime | None:
    if not r.get("d") or not r.get("z") or not re.fullmatch(r"\d{1,2}:\d\d", r["z"]):
        return None
    hh, mm = map(int, r["z"].split(":"))
    return dt.datetime.combine(dt.date.fromisoformat(r["d"]), dt.time(hh, mm))


def erstes_rennen(tag: list[dict], land: str) -> dt.datetime | None:
    """Start des 1. Rennens (Ortszeit) eines noch nicht gelaufenen Renntags, sonst None."""
    starts = [s for s in (start_dt(r, land) for r in tag) if s]
    if not starts or any(r.get("erg") for r in tag):
        return None
    return min(starts)


def im_fenster(d: str, erstes: dt.datetime, jetzt: dt.datetime) -> bool:
    """Darf jetzt festgeschrieben werden? Nie später als VORLAUF_MIN vor dem 1. Rennen;
    ab FENSTER_AB außerdem nicht früher als FENSTER_MIN vorher."""
    if jetzt > erstes - dt.timedelta(minutes=VORLAUF_MIN):
        return False  # zu spät: das erste Rennen beginnt gleich -> diesen Tag nicht mehr nachträglich tippen
    if d >= FENSTER_AB and jetzt < erstes - dt.timedelta(minutes=FENSTER_MIN):
        return False  # zu früh: erst 2 h vorher
    return True


def faellige(alt: dict, tr: list[dict], de: list[dict], hk: list[dict], jetzt: dict[str, dt.datetime] | None = None) -> list[str]:
    """Renntage (land|datum|bahn), die gerade im Festschreib-Fenster liegen und noch keine Tipps haben."""
    jetzt = jetzt or {l: jetzt_in(z) for l, z in ZONE.items()}
    tage = alt.get("tage", {})
    out = []
    for land, rennen in (("tr", tr), ("de", de), ("hk", hk)):
        for (d, b), tag in sorted(gruppen(rennen).items()):
            key = f"{land}|{d}|{b}"
            if key in tage or d < max(LIVE_START, FENSTER_AB) or d != jetzt[land].date().isoformat():
                continue
            erstes = erstes_rennen(tag, land)
            if erstes is not None and im_fenster(d, erstes, jetzt[land]):
                out.append(key)
    return out


def tipp_hash(wetten: list[dict]) -> str:
    kern = [{k: w[k] for k in ("t", "d", "b", "rid", "legs", "budget", "tip", "sel", "e", "misli") if k in w} for w in wetten]
    return hashlib.sha256(json.dumps(kern, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def live(alt: dict, tr: list[dict], de: list[dict], jetzt: dict[str, dt.datetime] | None = None, hk: list[dict] | None = None) -> tuple[dict, list[str]]:
    """Neue Renntage festschreiben (einmal, nie ändern) und alle gespeicherten Tipps neu auswerten.
    Gibt (neuer Stand, neue Siegel-Zeilen) zurück."""
    jetzt = jetzt or {l: jetzt_in(z) for l, z in ZONE.items()}
    tage = alt.get("tage", {})
    siegel = []
    for land, rennen, f in (("tr", tr, tipps_tr), ("de", de, tipps_de), ("hk", hk or [], tipps_hk)):
        if land not in jetzt:
            continue
        m = Modell(rennen)
        gq = Grundquote(rennen)
        heute = jetzt[land].date()
        for (d, b), tag in sorted(gruppen(rennen).items()):
            key = f"{land}|{d}|{b}"
            if key in tage or d < LIVE_START:
                continue
            tag_d = dt.date.fromisoformat(d)
            if not (heute <= tag_d <= heute + dt.timedelta(days=1)):
                continue  # erst am Vortag oder am Renntag festschreiben (dann stehen Startboxen und Nichtstarter fest)
            erstes = erstes_rennen(tag, land)
            if erstes is None or not im_fenster(d, erstes, jetzt[land]):
                continue
            if land == "tr" and jetzt[land] < erstes - dt.timedelta(minutes=AGF_WARTEN_MIN):
                beine = altili_beine(tag)
                if beine and not all(agf_da(r) for r in beine):
                    continue  # Altılı: auf die AGF warten (kommt am Renntag); spätestens 90 min vorher ohne AGF
            m.basis_sieg = gq.vor(d)
            neu = f(m, tag)
            if not neu:
                continue
            for w in neu:
                w["mv"] = MODELL_VERSION
            fest = utc_jetzt()
            h = tipp_hash(neu)
            tage[key] = {"fest": fest, "erstes": erstes.strftime("%Y-%m-%d %H:%M"), "zone": ZONE[land], "hash": h, "mv": MODELL_VERSION, "wetten": neu}
            siegel.append(f"{d};{land};{b};{fest};{erstes.strftime('%H:%M')} {ZONE[land]};{len(neu)};{h}")
    idx = {r["id"]: r for r in tr + de + (hk or [])}
    for v in tage.values():
        auswerten(v["wetten"], idx)
    return {"version": VERSION, "stand": utc_jetzt(), "start": LIVE_START, "tage": tage}, siegel


# ------------------------------------------------------------------ Ablauf
def code_lesen() -> str:
    c = os.environ.get("SEITEN_CODE", "")
    if not c:
        f = ROOT / "zugangscode.txt"
        if f.exists():
            c = f.read_text(encoding="utf-8-sig").strip()
    return c


def regeln() -> dict:
    return {"birim": BIRIM_STANDARD, "birim_1tl": sorted(BIRIM), "altili_budgets": list(ALTILI_BUDGETS), "min_kupon": MIN_KUPON,
            "altili_alpha": ALTILI_ALPHA, "agf_warten_min": AGF_WARTEN_MIN, "ikili_alpha": IKILI_ALPHA,
            "altili_min_treffer": {str(k): v for k, v in ALTILI_MIN_TREFFER.items()},
            "ikili_einsatz": IKILI_EINSATZ, "de_einsatz": DE_EINSATZ, "hk_einsatz": HK_EINSATZ, "vorlauf_min": VORLAUF_MIN, "fenster_min": FENSTER_MIN, "fenster_ab": FENSTER_AB, "live_start": LIVE_START}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("was", choices=["rueck", "live", "faellig"])
    ap.add_argument("--bin", action="store_true", help="Daten aus den verschlüsselten Dateien lesen (GitHub Actions)")
    ap.add_argument("--ohne-verbessern", action="store_true")
    a = ap.parse_args()
    code = code_lesen()
    tr, info = tr_daten.lade_tr(code, bevorzuge_bin=a.bin)
    de = de_umwandeln(tr_daten.lade_de(code, bevorzuge_bin=a.bin))
    hk = de_umwandeln(tr_daten.lade_hk(code, bevorzuge_bin=a.bin), "hk")
    print(f"Türkei: {len(tr)} Rennen ({info}), Deutschland: {len(de)} Rennen, Hongkong: {len(hk)} Rennen")
    if a.was == "rueck":
        w = rueckwirkend(tr, de, hk=hk)
        daten = {"version": VERSION, "stand": utc_jetzt(), "art": "rueckwirkend", "bis": LIVE_START, "regeln": regeln(), "modelle": MODELL_VERSIONEN, "wetten": w}
        if not a.ohne_verbessern:
            daten["verbessern"] = verbessern(tr)
        txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
        RUECK_JSON.parent.mkdir(parents=True, exist_ok=True)
        RUECK_JSON.write_text(txt, encoding="utf-8")
        if code:
            RUECK_BIN.write_bytes(verschluesseln(txt, code))
        zusammenfassung(w)
        print("Geschrieben:", RUECK_JSON.name, RUECK_BIN.name if code else "(ohne Code: keine .bin)")
        return 0
    alt = {}
    if code and LIVE_BIN.exists():
        alt = json.loads(entschluesseln(LIVE_BIN.read_bytes(), code))
    elif LIVE_JSON.exists():
        alt = json.loads(LIVE_JSON.read_text(encoding="utf-8"))
    if a.was == "faellig":
        f = faellige(alt, tr, de, hk)
        laender = sorted({k.split("|")[0] for k in f})
        print(f"Festschreiben fällig: {len(f)}", *f)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
                fh.write(f"faellig={len(f)}\nlaender={','.join(laender)}\n")
        return 0
    daten, siegel = live(alt, tr, de, hk=hk)
    daten["regeln"] = regeln()
    daten["modelle"] = MODELL_VERSIONEN
    txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    if code:
        LIVE_BIN.parent.mkdir(parents=True, exist_ok=True)
        LIVE_BIN.write_bytes(verschluesseln(txt, code))
    else:
        LIVE_JSON.write_text(txt, encoding="utf-8")
    if siegel:
        SIEGEL.parent.mkdir(parents=True, exist_ok=True)
        neu_datei = not SIEGEL.exists()
        with SIEGEL.open("a", encoding="utf-8") as f:
            if neu_datei:
                f.write("renntag;land;bahn;festgeschrieben_utc;erstes_rennen;wetten;sha256_der_tipps\n")
            for z in siegel:
                f.write(z + "\n")
    print(f"Live: {len(daten['tage'])} Renntage gespeichert, {len(siegel)} neu festgeschrieben")
    for z in siegel:
        print("  ", z.split(";")[:3])
    zusammenfassung([w for v in daten["tage"].values() for w in v["wetten"]])
    return 0


def zusammenfassung(wetten: list[dict]) -> None:
    g = defaultdict(lambda: [0, 0.0, 0.0, 0, 0])
    for w in wetten:
        k = w["t"] + (f" <{w['budget']}" if w["t"] == "altili" else "")
        x = g[k]
        x[3] += 1
        if w.get("st") in ("gewonnen", "verloren") and w.get("aus") is not None:
            x[0] += 1; x[1] += w["e"]; x[2] += w["aus"]; x[4] += 1 if w["st"] == "gewonnen" else 0
    for k, (n, e, a_, alle, t) in sorted(g.items()):
        roi = (a_ - e) / e * 100 if e else 0
        print(f"  {k:12s} Wetten {alle:5d}  gewertet {n:5d}  Treffer {t:4d}  Einsatz {e:12.2f}  Auszahlung {a_:12.2f}  ROI {roi:7.1f} %")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
