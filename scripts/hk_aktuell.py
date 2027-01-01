"""Aktuelle Rennen Hongkong vom Hong Kong Jockey Club (racing.hkjc.com) holen: Rennprogramm + Ergebnisse + Toto.

  python scripts/hk_aktuell.py                      # -> daten/HK/aktuell.json (lokale Ansicht)
  SEITEN_CODE=... python scripts/hk_aktuell.py --bin online/inhalt/hk.bin            # verschlüsselt für die Online-Seite
  SEITEN_CODE=... python scripts/hk_aktuell.py --bin online/inhalt/hk.bin --zurueck 60  # einmalig: Archiv nachholen

Regeln (geprüft 19.12.2026): racing.hkjc.com hat keine robots.txt (404 = keine Sperre); der HKJC-Disclaimer enthält
kein Verbot automatischer Abrufe. Wir laden langsam (eine Seite alle 3 Sekunden, wie bei deutscher-galopp.de),
ohne Login, nur die Renntage weniger Tage. Fertige Ergebnisse werden nie noch einmal geladen.

Seiten:
  Terminliste  /en-us/local/information/fixture?calyear=JJJJ&calmonth=M   (Kalender mit st.gif / hv.gif)
  Programm     /en-us/local/information/racecard?racedate=JJJJ/MM/TT&Racecourse=ST&RaceNo=n
  Ergebnis     /en-us/local/information/localresults?racedate=JJJJ/MM/TT&Racecourse=ST&RaceNo=n
Zeiten sind Hongkong-Ortszeit (Asia/Hong_Kong, ganzjährig UTC+8). Gewichte stehen in Pfund (lb), wir rechnen in kg um
und behalten lb. Toto-Auszahlungen (Dividend) gibt der HKJC je HK$10 Einsatz an; wir speichern sie je HK$1
(wie "Quoten zu 1 €" in Deutschland) und zusätzlich die Originalzeilen.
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
import de_aktuell as de  # noqa: E402  (holen, verschluesseln, alte_daten)

ROOT = Path(__file__).resolve().parent.parent
BASIS = "https://racing.hkjc.com"
INFO = BASIS + "/en-us/local/information/"
ZONE = "Asia/Hong_Kong"
TAGE_VORAUS = 4           # Programme erscheinen 2–3 Tage vorher
TAGE_ZURUECK = 4
ARCHIV_TAGE = 730
LB_KG = 0.45359237
BAHNEN = {"ST": "Sha Tin", "HV": "Happy Valley"}
EINHEIT = 10              # HKJC-Dividenden gelten je HK$10

_MONATE = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                        "september", "october", "november", "december"], 1)}


def _soup(html: str):
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "html.parser")


def _t(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def _zahl(s) -> float | None:
    m = re.search(r"\d[\d,]*(?:\.\d+)?", s or "")
    return float(m.group(0).replace(",", "")) if m else None


def _ganz(x):
    return int(x) if x is not None and float(x).is_integer() else x


def kg(lb) -> float | None:
    return round(lb * LB_KG, 1) if lb else None


# ------------------------------------------------------------------ Abstände (LBW = Längen hinter dem Sieger)
_LBW = {"NOSE": 0.05, "SH": 0.1, "HD": 0.2, "N": 0.3, "---": 0.0, "DH": 0.0}


def lbw(s: str | None) -> float | None:
    """'1-1/2' -> 1.5; '3/4' -> 0.75; 'SH' -> 0.1; '12' -> 12; '---' (Sieger) -> 0.0; leer -> None."""
    t = (s or "").strip().upper()
    if not t:
        return None
    if t in _LBW:
        return _LBW[t]
    m = re.fullmatch(r"(?:(\d+)-)?(\d+)/(\d+)", t)
    if m:
        return (int(m.group(1)) if m.group(1) else 0) + int(m.group(2)) / int(m.group(3))
    m = re.fullmatch(r"\d+(?:\.\d+)?", t)
    return float(t) if m else None


def zeit_s(s: str | None) -> float | None:
    """'2:17.35' -> 137.35; '57.12' -> 57.12."""
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)", (s or "").strip())
    if not m:
        return None
    return round((int(m.group(1)) * 60 if m.group(1) else 0) + float(m.group(2)), 2)


def name_ohne_code(s: str) -> str:
    """'PERFECT PAIRING (J331)' -> 'PERFECT PAIRING'."""
    return re.sub(r"\s*\([A-Z]\d{3}\)\s*$", "", (s or "").strip())


def jockey(s: str) -> str:
    """'H Bentley (-2)' -> 'H Bentley' (Erlaubnis in Klammern ist kein Teil des Namens)."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", (s or "").strip())


# ------------------------------------------------------------------ Terminliste
def lies_termine(html: str, jahr: int, monat: int) -> list[dict]:
    """Kalender: Zellen mit Tageszahl + Bild st.gif/hv.gif = Renntag in Sha Tin / Happy Valley."""
    s = _soup(html)
    out = []
    for tab in s.find_all("table"):
        kopf = _t(tab.find("tr"))
        if not re.fullmatch(rf"0?{monat}/{jahr}", kopf):
            continue
        for td in tab.find_all("td"):
            m = re.match(r"(\d{1,2})\b", _t(td))
            if not m:
                continue
            for img in td.find_all("img"):
                b = re.search(r"/fixture/(st|hv)\.(?:gif|png)", img.get("src", ""), re.I)
                if b:
                    out.append({"d": f"{jahr}-{monat:02d}-{int(m.group(1)):02d}", "c": b.group(1).upper()})
                    break
        break
    # Zellen des Vor-/Folgemonats (graue Zahlen) stehen am Rand: nur plausible Tage behalten
    return sorted({(x["d"], x["c"]): x for x in out if _gueltig(x["d"])}.values(), key=lambda x: x["d"])


def _gueltig(d: str) -> bool:
    try:
        dt.date.fromisoformat(d)
        return True
    except ValueError:
        return False


def renn_nummern(html: str, art: str) -> list[int]:
    """Alle RaceNo=… Links der Seite (Programm oder Ergebnis) -> [1, 2, …]."""
    nrs = {int(n) for n in re.findall(rf"(?:{art})?\?racedate=[\d/%F]+&(?:amp;)?Racecourse=\w+&(?:amp;)?RaceNo=(\d+)", html)}
    return sorted(nrs | {1}) if nrs else []


# ------------------------------------------------------------------ Programm (racecard)
_SPALTEN_P = {"Horse No.": "nr", "Horse": "n", "Wt.": "lb", "Jockey": "j", "Draw": "box", "Trainer": "t", "Rtg.": "rtg",
              "Age": "a", "Sex": "sex", "Gear": "ausr", "Last 6 Runs": "form", "Over Wt.": "uebergew"}


def lies_programm(html: str) -> dict | None:
    s = _soup(html)
    text = _t(s)
    m = re.search(r"Race (\d+) - (.+?) (?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), (\w+) (\d{1,2}), (\d{4}), "
                  r"(Sha Tin|Happy Valley), (\d{1,2}:\d\d) (.+?)(?= SETUP| MY STARTER|$)", text)
    if not m:
        return None
    rest = m.group(8)
    r = {"nr": int(m.group(1)), "name": m.group(2).strip(), "d": f"{m.group(5)}-{_MONATE[m.group(3).lower()]:02d}-{int(m.group(4)):02d}",
         "bahn": m.group(6), "z": m.group(7).zfill(5)}
    belag = "Kunststoff (AWT)" if re.search(r"All Weather", rest, re.I) else "Gras" if re.search(r"\bTurf\b", rest) else None
    d = re.search(r"(\d{3,4})M\b", rest)
    r["dist"] = int(d.group(1)) if d else None
    g = re.search(r"\d{3,4}M, ([A-Za-z ]+?)(?: Prize Money|,|$)", rest)
    going = g.group(1).strip() if g else None
    r["boden"] = ", ".join(x for x in (belag, going) if x) or None
    p = re.search(r"Prize Money: \$([\d,]+)", rest)
    r["preis"] = _ganz(_zahl(p.group(1))) if p else None
    k = re.search(r"Rating: [\d-]+, (.+)$", rest) or re.search(r"Prize Money: \$[\d,]+, (.+)$", rest)
    r["kat"] = k.group(1).strip() if k else None
    tab = s.find("table", class_="starter")
    pferde = []
    if tab is not None:
        zeilen = tab.find_all("tr")
        kopf = [_t(c) for c in zeilen[0].find_all(["th", "td"])] if zeilen else []
        for tr in zeilen[1:]:
            zellen = [_t(c) for c in tr.find_all("td")]
            if len(zellen) < len(kopf) or not zellen or not re.fullmatch(r"\d+", zellen[0]):
                continue
            x = {}
            for i, h in enumerate(kopf):
                f = _SPALTEN_P.get(h)
                if f:
                    x[f] = zellen[i]
            pf = {"nr": int(x["nr"]), "n": x.get("n", "").strip()}
            if re.fullmatch(r"\d+", x.get("box", "")):
                pf["box"] = int(x["box"])
            lb = _zahl(x.get("lb"))
            if lb:
                pf["lb"], pf["kg"] = _ganz(lb), kg(lb)
            for f in ("t", "ausr", "form", "sex"):
                if x.get(f) and x[f] != "-":
                    pf[f] = x[f]
            if x.get("j"):
                pf["j"] = jockey(x["j"])
            if re.fullmatch(r"\d+", x.get("a", "")):
                pf["a"] = int(x["a"])
            if re.fullmatch(r"\d+", x.get("rtg", "")):
                pf["rtg"] = int(x["rtg"])
            pferde.append(pf)
    r["p"] = pferde
    r["erg"] = 0
    return r if pferde else None


# ------------------------------------------------------------------ Ergebnis (localresults)
_POOLS = {"WIN": "sieg", "PLACE": "platz", "QUINELLA": "quinella", "QUINELLA PLACE": "quinella_place",
          "FORECAST": "forecast", "TIERCE": "tierce", "TRIO": "trio", "FIRST 4": "first4", "QUARTET": "quartet"}


def lies_dividenden(s) -> tuple[list, dict]:
    """Tabelle 'Dividend': Pool | Gewinnkombination | Dividende (HK$ je HK$10). Folgezeilen ohne Pool gehören zum
    Pool davor (z. B. 3 Platz-Zeilen). Ergebnis: (Originalzeilen, Quoten je HK$1 nach Wettart)."""
    zeilen, quoten = [], {}
    for tab in s.find_all("table"):
        if not _t(tab.find("tr")).startswith("Dividend"):
            continue
        pool = None
        for tr in tab.find_all("tr")[1:]:
            z = [_t(c) for c in tr.find_all("td")]
            if not z or z[0] == "Pool":
                continue
            if len(z) >= 3 and not re.match(r"[\d,]", z[0]):
                pool, komb, wert = z[0].upper(), z[1], z[2]
            elif len(z) >= 2 and pool:
                komb, wert = z[0], z[1]
            else:
                continue
            w = _zahl(wert)
            if w is None or not re.search(r"\d", komb):
                continue  # "REFUND", "NOT WIN" usw.
            zeilen.append([pool, komb, w])
            art = _POOLS.get(pool)
            if art:
                quoten.setdefault(art, []).append([komb, round(w / EINHEIT, 4)])
        break
    return zeilen, quoten


def lies_ergebnis(html: str) -> dict | None:
    s = _soup(html)
    kopf_tab = None
    for tab in s.find_all("table"):
        if re.match(r"RACE \d+", _t(tab.find("tr"))):
            kopf_tab = tab
            break
    erg_tab = None
    for tab in s.find_all("table"):
        z0 = tab.find("tr")
        if z0 is not None and _t(z0).startswith("Pla. Horse No."):
            erg_tab = tab
            break
    if kopf_tab is None or erg_tab is None:
        return None
    # Kopf zeilenweise: [RACE 1 (277)] [Class 5 - 2200M - (40-0) | Going : | GOOD] [HERON HANDICAP | Course : | TURF - "C" Course]
    #                   [HK$ 875,000 | Time : | (14.23) … (2:17.35)]
    r = {"nr": int(re.match(r"RACE (\d+)", _t(kopf_tab.find("tr"))).group(1))}
    going = kurs = None
    zeiten = []
    for tr in kopf_tab.find_all("tr")[1:]:
        z = [_t(c) for c in tr.find_all("td")]
        if len(z) < 3 or not z[0] and not z[1]:
            continue
        m = re.match(r"(.+?) - (\d{3,4})M\b", z[0])
        if m:
            r["kat"], r["dist"] = m.group(1).strip(), int(m.group(2))
        elif z[0].startswith("HK$"):
            r["preis"] = _ganz(_zahl(z[0]))
        elif z[0] and z[1].startswith("Course"):
            r["name"] = z[0]
        if z[1].startswith("Going"):
            going = z[2]
        elif z[1].startswith("Course"):
            kurs = z[2]
        elif z[1].startswith("Time"):
            zeiten = [x.strip("()") for x in z[2:] if re.fullmatch(r"\(?[\d:.]+\)?", x)]
    belag = None if not kurs else ("Kunststoff (AWT)" if kurs.upper().startswith("ALL") else "Gras")
    r["boden"] = ", ".join(x for x in (belag, going.title() if going else None) if x) or None
    pferde = []
    kopfz = [_t(c) for c in erg_tab.find("tr").find_all(["th", "td"])]
    idx = {h: i for i, h in enumerate(kopfz)}
    for tr in erg_tab.find_all("tr")[1:]:
        z = [_t(c) for c in tr.find_all("td")]
        if len(z) < len(kopfz):
            continue
        nr = z[idx["Horse No."]]
        pl = z[idx["Pla."]]
        pf = {"nr": int(nr) if nr.isdigit() else None, "n": name_ohne_code(z[idx["Horse"]]), "j": jockey(z[idx["Jockey"]]),
              "t": z[idx["Trainer"]]}
        m = re.match(r"(\d+)", pl)
        if m:
            pf["pl"] = int(m.group(1))
            if "DH" in pl:
                pf["dh"] = 1
        else:
            pf["st"] = pl or "?"   # WV, WV-A, PU, UR, FE, DNF, TNP …
        lb = _zahl(z[idx["Act. Wt."]])
        if lb:
            pf["lb"], pf["kg"] = _ganz(lb), kg(lb)
        b = z[idx["Dr."]]
        if b.isdigit():
            pf["box"] = int(b)
        a = lbw(z[idx["LBW"]]) if "pl" in pf else None
        if a is not None:
            pf["ab"] = a
        zs = zeit_s(z[idx["Finish Time"]])
        if zs:
            pf["zs"] = zs
        q = _zahl(z[idx["Win Odds"]])
        if q:
            pf["q"] = q
        lauf = z[idx["Running Position"]] if "Running Position" in idx else ""
        if lauf:
            pf["lauf"] = lauf
        pferde.append(pf)
    r["p"] = pferde
    r["zeit_s"] = zeit_s(zeiten[-1]) if zeiten else None
    zeilen, quoten = lies_dividenden(s)
    r["div"] = zeilen
    r["quoten"] = quoten or None
    # Endgültig erst, wenn Plätze UND die Siegdividende veröffentlicht sind
    r["erg"] = 1 if any(p.get("pl") for p in pferde) and quoten.get("sieg") else 0
    return r


# ------------------------------------------------------------------ Zusammenführen
def rid(d: str, c: str, nr: int) -> str:
    return f"HK-{d.replace('-', '')}-{c}-{nr}"


def url(art: str, d: str, c: str, nr: int) -> str:
    return f"{INFO}{art}?racedate={d.replace('-', '/')}&Racecourse={c}&RaceNo={nr}"


def einordnen(r: dict, d: str, c: str, nr: int, src: str, alt: dict | None) -> dict:
    """Ergebnis/Programm + Angaben aus dem alten Stand (Startzeit, Name, Form aus dem Programm)."""
    alt = alt or {}
    r = dict(r)
    r["id"], r["d"], r["nr"], r["src"] = rid(d, c, nr), d, nr, src
    r["bahn"], r["b"] = BAHNEN[c], c.lower()
    for k in ("z", "name", "kat", "dist", "boden", "preis"):
        if not r.get(k) and alt.get(k):
            r[k] = alt[k]
    if r.get("erg") and alt.get("p"):
        prog = {p.get("nr"): p for p in alt["p"]}
        for p in r["p"]:
            a = prog.get(p.get("nr")) or {}
            for k in ("a", "rtg", "form", "ausr", "sex"):
                if k in a and k not in p:
                    p[k] = a[k]
    if r.get("erg") and alt.get("src") and "racecard" in alt["src"]:
        r["prog_src"] = alt["src"]
    return {k: v for k, v in r.items() if v not in (None, "", [])} | {"p": r["p"]}


def sammeln(alt: dict, heute: dt.date, jetzt: dt.datetime, zurueck: int | None = None, holen=None) -> dict:
    holen = holen or de.holen
    alt_r = {r["id"]: r for r in alt.get("rennen", [])}
    neu: dict[str, dict] = {}
    grenze = (heute - dt.timedelta(days=ARCHIV_TAGE)).isoformat()
    for k, r in alt_r.items():
        if r.get("erg") and r.get("d", "") >= grenze:
            neu[k] = r
    zurueck = zurueck if zurueck is not None else TAGE_ZURUECK
    von, bis = heute - dt.timedelta(days=zurueck), heute + dt.timedelta(days=TAGE_VORAUS)
    monate = sorted({(x.year, x.month) for x in (von + dt.timedelta(days=i) for i in range((bis - von).days + 1))})
    termine = []
    fehler = 0
    for j, m in monate:
        u = f"{INFO}fixture?calyear={j}&calmonth={m:02d}"   # zweistellig: bei calmonth=1 kommt eine leere Seite
        print("Terminliste:", u)
        try:
            termine += lies_termine(holen(u), j, m)
        except Exception as e:
            print("  übersprungen:", e); fehler += 1
    termine = [t for t in termine if von.isoformat() <= t["d"] <= bis.isoformat()]
    print("Renntage:", ", ".join(f"{t['d']} {t['c']}" for t in termine) or "keine")
    for t in termine:
        d, c = t["d"], t["c"]
        tag_alt = {r["nr"]: r for r in list(alt_r.values()) + list(neu.values()) if r.get("d") == d and r.get("b") == c.lower()}
        nrs = sorted(tag_alt) or [1]
        gesehen: set[int] = set()
        while nrs:
            nr = nrs.pop(0)
            if nr in gesehen:
                continue
            gesehen.add(nr)
            k = rid(d, c, nr)
            entdecken = nr == 1 and len(tag_alt) <= 1   # Renntag noch unbekannt: Seite 1 liefert die Links zu allen Rennen
            if k in neu and neu[k].get("erg") and not entdecken:
                continue
            a = alt_r.get(k) or {}
            start = None
            if a.get("z"):
                hh, mm = map(int, a["z"].split(":"))
                start = dt.datetime.combine(dt.date.fromisoformat(d), dt.time(hh, mm))
            gelaufen = d < heute.isoformat() or (d == heute.isoformat() and start is not None and jetzt >= start + dt.timedelta(minutes=20))
            try:
                if gelaufen:
                    u = url("localresults", d, c, nr)
                    html = holen(u)
                    r = lies_ergebnis(html)
                    if k in neu and neu[k].get("erg"):
                        pass  # schon im Archiv, Seite nur für die Links geladen
                    elif r is None or not r["erg"]:
                        print(f"  {d} {c} R{nr}: noch kein endgültiges Ergebnis")
                        if r and any(p.get("pl") for p in r["p"]) and a:
                            a = dict(a); a["vorl"] = [p["nr"] for p in sorted(r["p"], key=lambda p: p.get("pl") or 99) if p.get("pl")][:4]
                            neu[k] = a
                        elif a:
                            neu[k] = a
                    else:
                        neu[k] = einordnen(r, d, c, nr, u, a)
                    neue = renn_nummern(html, "localresults")
                elif not gelaufen:
                    u = url("racecard", d, c, nr)
                    html = holen(u)
                    r = lies_programm(html)
                    if r is None:
                        print(f"  {d} {c} R{nr}: noch kein Programm")
                        neue = []
                    else:
                        if r["d"] != d:
                            print(f"  {d} {c} R{nr}: Seite zeigt anderen Tag ({r['d']}) – übersprungen")
                            neue = []
                        else:
                            neu[k] = einordnen(r, d, c, nr, u, a)
                            neue = renn_nummern(html, "racecard")
                else:
                    neue = []
            except Exception as e:
                print("  übersprungen:", d, c, nr, e); fehler += 1; neue = []
            for n in neue:
                if n not in gesehen and n not in nrs:
                    nrs.append(n)
            nrs.sort()
            if k in neu:
                x = neu[k]
                print(f"  {d} {x.get('z') or '--:--'} {x['bahn']} R{nr}: {len(x['p'])} Pferde{' (Ergebnis)' if x.get('erg') else ''}")
    rennen = sorted(neu.values(), key=lambda r: (r.get("d", ""), r.get("b", ""), r.get("nr") or 0))
    return {"stand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "quelle": "racing.hkjc.com",
            "zone": ZONE, "waehrung": "HK$", "rennen": rennen, "fehler": fehler}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "HK" / "aktuell.json"))
    ap.add_argument("--bin", default=None, help="verschlüsselte Ausgabe (braucht SEITEN_CODE)")
    ap.add_argument("--zurueck", type=int, default=None, help="so viele Tage zurück Ergebnisse holen (einmalig fürs Archiv)")
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – die verschlüsselte Datei wird nicht geschrieben.")
        return 0
    import zoneinfo
    jetzt = dt.datetime.now(zoneinfo.ZoneInfo(ZONE)).replace(tzinfo=None)
    alt = de.alte_daten(pfad_json, pfad_bin, code)
    daten = sammeln(alt, jetzt.date(), jetzt, a.zurueck)
    kommend = [r for r in daten["rennen"] if r.get("d", "") >= jetzt.date().isoformat()]
    print(f"Fertig: {len(daten['rennen'])} Rennen gesamt, {len(kommend)} heute/kommend, {daten['fehler']} Fehler")
    if not daten["rennen"]:
        print("Keine Rennen gelesen – nichts überschrieben.")
        return 1
    txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    if pfad_bin:
        pfad_bin.parent.mkdir(parents=True, exist_ok=True)
        pfad_bin.write_bytes(de.verschluesseln(txt, code))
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
