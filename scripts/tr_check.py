"""Türkei-Rennen mit einer zweiten Quelle gegenprüfen (bayganyan.com) und AGF ergänzen.

  python scripts/tr_check.py                                         # prüft daten/TR_AKTUELL/aktuell.json
  SEITEN_CODE=... python scripts/tr_check.py --bin online/inhalt/tr.bin   # prüft die verschlüsselte Datei

bayganyan.com/agf-tablosu zeigt auf EINER Seite alle Altılı-Ayaks des Tages (alle Hipodrome) mit
Startnummer, Pferd, Jockey (TJK-Kürzel), Nichtstarter, AGF und nach dem Rennen den Platz.
robots.txt: für ClaudeBot Crawl-delay 10 s, keine Adressen mit "?" -> wir laden genau eine Seite je Lauf.

Zusätzlich je Stadt mit Rennen heute die Programmseite bayganyan.com/<stadt>-yaris-programi (ohne "?"):
  Uhrzeit, Distanz und Boden ALLER Koşular sowie das volle Feld (Box, Kilo, Jockey) der 1. Koşu.
  Zwischen zwei Abrufen 10 s Pause (Crawl-delay).

Verglichen wird je Rennen (gleiche Bahn, gleicher Tag, gleiche Koşu-Nr) mit yenibeygir:
  Uhrzeit, Distanz, Boden, Pferdename je Startnummer, Jockey, Box, Kilo, Nichtstarter, Platz – soweit die
  zweite Quelle das Feld liefert. Welche Felder geprüft wurden, steht in "f" (für den Hinweis auf der Seite).
Ergebnis in tr.bin unter "pruefung": {rennen_id: {"ok": true/false, "abw": [...], "q": "bayganyan.com", "t": Zeit}}.
Fehlende AGF-Werte werden aus der zweiten Quelle ergänzt (Feld "agf", Herkunft "agfq": "bg").
TJK-Dateien des Nutzers bleiben die offizielle Quelle und haben auf der Seite Vorrang.

WICHTIG: bayganyan.com sperrt Rechenzentren (GitHub Actions bekommt 403). Darum läuft die Prüfung auf dem PC
(pruefen_pc.cmd) und schreibt eine EIGENE Datei online/inhalt/pruef.bin, die GitHub nie anfasst:
  SEITEN_CODE=... python scripts/tr_check.py --pc online/inhalt/pruef.bin
Die Seite liest pruef.bin zusätzlich zu tr.bin und legt ✓/⚠ und AGF darüber.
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

try:
    import requests
except ImportError:  # Tests ohne Internet
    requests = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import alte_daten, verschluesseln  # noqa: E402
from tr_aktuell import BAHNEN, tr_slug  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
URL = "https://bayganyan.com/agf-tablosu"
PROG_URL = "https://bayganyan.com/{}-yaris-programi"
UA = "Mozilla/5.0 (compatible; Pferderennen-Statistik privat; 1 Seite/10s)"


# ------------------------------------------------------------------ Nuxt-Daten lesen
def nuxt_daten(html: str):
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    d = json.loads(m.group(1))
    memo: dict = {}

    def h(i):
        if not isinstance(i, int) or isinstance(i, bool):
            return i
        if i < 0:
            return None
        if i in memo:
            return memo[i]
        v = d[i]
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in ("Reactive", "ShallowReactive", "Ref", "ShallowRef", "EmptyRef", "EmptyShallowRef"):
                r = h(v[1]) if len(v) > 1 else None
                memo[i] = r
                return r
            if v and isinstance(v[0], str) and v[0] == "Date":
                return v[1]
            if v and isinstance(v[0], str) and v[0] == "Set":
                return [h(x) for x in v[1:]]
            out: list = []
            memo[i] = out
            out.extend(h(x) for x in v)
            return out
        if isinstance(v, dict):
            out2: dict = {}
            memo[i] = out2
            for k, x in v.items():
                out2[k] = h(x)
            return out2
        return v
    return h(0)


def bg_rennen(html: str) -> dict:
    """{(datum, bahn, nr): {"pferde": {nr: {...}}, "ergebnis": bool}} aus der AGF-Seite."""
    root = nuxt_daten(html) or {}
    out: dict = {}
    for key, wert in (root.get("data") or {}).items():
        if not key.startswith("agf-hub") or not isinstance(wert, dict):
            continue
        datum = key.rsplit("-", 3)[-3:]
        datum = "-".join(datum) if len(datum) == 3 else None
        for blk in wert.get("blocks") or []:
            b = tr_slug((blk.get("city") or {}).get("key", "")).lower()
            if b not in BAHNEN:
                continue
            for six in blk.get("sixes") or []:
                d = datum or (six.get("closes_at") or "")[:10]
                for leg in six.get("legs") or []:
                    nr = leg.get("race_no")
                    if not nr:
                        continue
                    r = out.setdefault((d, b, int(nr)), {"pferde": {}, "ergebnis": False, "kopf": {}})
                    r["ergebnis"] = r["ergebnis"] or bool(leg.get("is_result"))
                    for p in leg.get("horses") or []:
                        if p.get("no"):
                            r["pferde"][int(p["no"])] = {"n": p.get("name") or "", "j": p.get("jockey") or "",
                                                          "ns": bool(p.get("dropped")), "pl": p.get("place"), "agf": p.get("agf")}
    return out


def _zahl(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def bg_programm(html: str) -> dict:
    """Programmseite einer Stadt: {(datum, bahn, nr): {"kopf": {z, dist, boden}, "pferde": {...}, "ergebnis": bool}}."""
    root = nuxt_daten(html) or {}
    out: dict = {}
    for key, wert in (root.get("data") or {}).items():
        m = re.match(r"h2-races-program-(\d{4}-\d\d-\d\d)-(.+)$", key)
        if m and isinstance(wert, dict):
            b = tr_slug(m.group(2)).lower()
            if b not in BAHNEN:
                continue
            for r in wert.get("data") or []:
                nr = (r.get("run") or {}).get("key")
                if not nr:
                    continue
                e = out.setdefault((m.group(1), b, int(nr)), {"pferde": {}, "ergebnis": False, "kopf": {}})
                e["kopf"] = {"z": r.get("time"), "dist": r.get("length"), "boden": (r.get("type") or {}).get("text")}
                e["ergebnis"] = e["ergebnis"] or bool(r.get("is_result"))
    for key, wert in (root.get("data") or {}).items():
        m = re.match(r"h2-programs-(\d{4}-\d\d-\d\d)([a-z]+)(\d+)$", key)
        if not m or not isinstance(wert, dict):
            continue
        b = tr_slug(m.group(2)).lower()
        if b not in BAHNEN:
            continue
        e = out.setdefault((m.group(1), b, int(m.group(3))), {"pferde": {}, "ergebnis": False, "kopf": {}})
        for p in wert.get("data") or []:
            if not p.get("number"):
                continue
            j = p.get("jockey") or {}
            e["pferde"][int(p["number"])] = {"n": (p.get("horse") or {}).get("name") or "", "j": j.get("full_name") or j.get("name") or "",
                                              "ns": bool(p.get("is_dropped")), "pl": p.get("place"), "agf": (p.get("agf1") or {}).get("percent"),
                                              "box": p.get("start"), "kg": _zahl(j.get("kg"))}
    return out


def zusammen(agf: dict, prog: dict) -> dict:
    """AGF-Seite und Programmseiten vereinen: Kopf aus dem Programm, Pferde aus beiden (Programm ergänzt Box/Kilo)."""
    out = {k: {"pferde": {n: dict(p) for n, p in v["pferde"].items()}, "ergebnis": v["ergebnis"], "kopf": dict(v.get("kopf") or {})} for k, v in agf.items()}
    for k, v in prog.items():
        e = out.setdefault(k, {"pferde": {}, "ergebnis": False, "kopf": {}})
        e["kopf"].update({x: y for x, y in (v.get("kopf") or {}).items() if y})
        e["ergebnis"] = e["ergebnis"] or v["ergebnis"]
        for n, p in v["pferde"].items():
            q = e["pferde"].setdefault(n, {})
            for f, w in p.items():
                if w not in (None, "") and (q.get(f) in (None, "") or f in ("box", "kg")):
                    q[f] = w
            q.setdefault("ns", False)
    return out


# ------------------------------------------------------------------ Vergleich
def falte(s: str) -> str:
    s = (s or "").replace("i", "İ").replace("ı", "I").upper()
    s = s.translate(str.maketrans("ÇĞİÖŞÜÂÎÛ", "CGIOSUAIU"))
    return re.sub(r"[^A-Z0-9]", "", s)


def kuerzel_passt(kurz: str, voll: str) -> bool:
    """'M.A.AKGÖBEK' passt zu 'MEHMET ALİ AKGÖBEK'; 'SEV.BEKTAŞ' zu 'SEVDA BEKTAŞ'."""
    k = [falte(x) for x in re.split(r"[.\s]+", kurz or "") if x]
    v = [falte(x) for x in re.split(r"[.\s]+", voll or "") if x]
    if not k or not v:
        return True  # nichts zu vergleichen
    if k[-1] != v[-1]:
        return False
    kv, vv = k[:-1], v[:-1]
    if "." not in (voll or ""):  # voller Name: jedes Kürzel muss Anfang eines Vornamens sein
        return len(kv) <= len(vv) and all(vv[i].startswith(kv[i]) for i in range(len(kv)))
    return all(a.startswith(b) or b.startswith(a) for a, b in zip(kv, vv))


def felder(bg: dict) -> list[str]:
    """Welche Angaben die zweite Quelle für dieses Rennen liefert (= geprüft wurden)."""
    k, f = bg.get("kopf") or {}, []
    if k.get("z"):
        f.append("Uhrzeit")
    if k.get("dist"):
        f.append("Distanz")
    if k.get("boden"):
        f.append("Boden")
    ps = list(bg["pferde"].values())
    if ps:
        f.append("Pferde")
        if any(p.get("j") for p in ps):
            f.append("Jockey")
        if any(p.get("box") for p in ps):
            f.append("Box")
        if any(p.get("kg") for p in ps):
            f.append("Kilo")
        if bg["ergebnis"] and any(p.get("pl") for p in ps):
            f.append("Ergebnis")
    return f


def vergleiche(r: dict, bg: dict) -> list[str]:
    abw = []
    k = bg.get("kopf") or {}
    if k.get("z") and r.get("z") and k["z"] != r["z"]:
        abw.append(f"Uhrzeit {r['z']} / {k['z']}")
    if k.get("dist") and r.get("dist") and int(k["dist"]) != int(r["dist"]):
        abw.append(f"Distanz {r['dist']} / {k['dist']}")
    if k.get("boden") and r.get("boden") and falte(k["boden"])[:1] != falte(r["boden"])[:1]:
        abw.append(f"Boden {r['boden']} / {k['boden']}")
    ip = {int(p["nr"]): p for p in r.get("p", []) if p.get("nr")}
    for nr, q in sorted(bg["pferde"].items()):
        p = ip.get(nr)
        if not p:
            abw.append(f"Nr {nr} {q['n']}: fehlt bei yenibeygir")
            continue
        if falte(p.get("n")) != falte(q["n"]):
            abw.append(f"Nr {nr}: Pferd {p.get('n')} / {q['n']}")
            continue
        if q["j"] and p.get("j") and not kuerzel_passt(q["j"], p["j"]):
            abw.append(f"Nr {nr} {q['n']}: Jockey {p.get('j')} / {q['j']}")
        if q.get("box") and p.get("box") and int(q["box"]) != int(p["box"]):
            abw.append(f"Nr {nr} {q['n']}: Box {p.get('box')} / {q['box']}")
        if q.get("kg") and p.get("kg") and abs(float(q["kg"]) - float(p["kg"])) > 0.01:
            abw.append(f"Nr {nr} {q['n']}: Kilo {p.get('kg')} / {q['kg']}")
        ns_yb = p.get("st") == "nichtstarter"
        if q["ns"] != ns_yb and not (q["ns"] and p.get("pl") is None and r.get("erg")):
            abw.append(f"Nr {nr} {q['n']}: Nichtstarter {'ja' if ns_yb else 'nein'} / {'ja' if q['ns'] else 'nein'}")
        if bg["ergebnis"] and r.get("erg") and q["pl"] and p.get("pl") and int(q["pl"]) != int(p["pl"]):
            abw.append(f"Nr {nr} {q['n']}: Platz {p.get('pl')} / {q['pl']}")
    for nr, p in ip.items():
        if bg["pferde"] and nr not in bg["pferde"] and p.get("st") != "nichtstarter":
            abw.append(f"Nr {nr} {p.get('n')}: fehlt bei bayganyan")
    return abw


def pruefen(tr: dict, bg: dict, jetzt: str) -> dict:
    """Vergleicht und ergänzt AGF. Gibt Zusammenfassung zurück; schreibt tr["pruefung"]."""
    pr = dict(tr.get("pruefung") or {})
    n = n_abw = n_agf = 0
    arten: dict = {}
    for r in tr.get("rennen", []):
        k = (r.get("d"), r.get("b"), int(r["nr"]) if r.get("nr") else None)
        q = bg.get(k)
        if not q:
            continue
        n += 1
        abw = vergleiche(r, q)
        for a in abw:
            art = re.search(r"^(Uhrzeit|Distanz|Boden)|: (Pferd|Jockey|Box|Kilo|Nichtstarter|Platz)|(fehlt bei \w+)", a)
            art = (art.group(1) or art.group(2) or art.group(3)) if art else "sonst"
            arten[art] = arten.get(art, 0) + 1
        if abw:
            n_abw += 1
        pr[r["id"]] = {"ok": not abw, "abw": abw[:12], "q": "bayganyan.com", "t": jetzt, "erg": 1 if q["ergebnis"] else 0, "f": felder(q)}
        ip = {int(p["nr"]): p for p in r.get("p", []) if p.get("nr")}
        for nr, qq in q["pferde"].items():
            p = ip.get(nr)
            if p and qq.get("agf") is not None and (p.get("agf") is None or p.get("agfq") == "bg") and not r.get("erg"):
                p["agf"], p["agfq"] = round(float(qq["agf"]), 2), "bg"
                n_agf += 1
    grenze = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    ids = {r["id"]: r.get("d", "") for r in tr.get("rennen", [])}
    tr["pruefung"] = {k: v for k, v in pr.items() if ids.get(k, "") >= grenze}
    return {"verglichen": n, "mit_abweichung": n_abw, "agf": n_agf, "arten": arten}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "TR_AKTUELL" / "aktuell.json"))
    ap.add_argument("--bin", default=None)
    ap.add_argument("--html", default=None, help="gespeicherte Seite statt Abruf (Tests)")
    ap.add_argument("--programm", nargs="*", default=None, help="gespeicherte Programmseiten (Tests)")
    ap.add_argument("--pc", default=None, help="Ergebnis nur als eigene Datei (pruef.bin) schreiben; tr.bin nur lesen")
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – nichts geprüft.")
        return 0
    pfad_pc = Path(a.pc) if a.pc else None
    if pfad_pc and not code:
        print("Kein SEITEN_CODE – nichts geprüft.")
        return 0
    if pfad_pc and not pfad_bin:
        pfad_bin = ROOT / "online" / "inhalt" / "tr.bin"
    tr = alte_daten(pfad_json if not pfad_bin else Path("-"), pfad_bin, code)
    if pfad_pc:  # bisherige Prüfungen aus pruef.bin weiterführen
        tr["pruefung"] = alte_daten(Path("-"), pfad_pc, code).get("pruefung") or {}
    if not tr.get("rennen"):
        print("Keine Türkei-Daten.")
        return 1
    if a.html:
        html = Path(a.html).read_text(encoding="utf-8")
    else:
        r = requests.get(URL, headers={"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9"}, timeout=40)
        r.raise_for_status()
        r.encoding = "utf-8"
        html = r.text
    bg = bg_rennen(html)
    if a.programm is not None:  # Tests: gespeicherte Programmseiten
        for f in a.programm:
            bg = zusammen(bg, bg_programm(Path(f).read_text(encoding="utf-8")))
    elif not a.html:
        heute = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date().isoformat()  # Türkei-Zeit
        staedte = sorted({r["b"] for r in tr["rennen"] if r.get("d") == heute and r.get("b") in BAHNEN})
        for b_ in staedte:
            time.sleep(10)  # Crawl-delay laut robots.txt
            try:
                rq = requests.get(PROG_URL.format(b_), headers={"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9"}, timeout=40)
                rq.raise_for_status()
                rq.encoding = "utf-8"
                pg = bg_programm(rq.text)
                print(f"bayganyan Programm {b_}: {sum(1 for k in pg if k[1] == b_)} Koşular")
                bg = zusammen(bg, pg)
            except Exception as e:  # eine Stadt stoppt die anderen nicht
                print(f"bayganyan Programm {b_}: Fehler {e}")
    if not bg:
        print("bayganyan: keine Rennen gelesen (Seite geändert?) – nichts geändert.")
        return 1
    jetzt = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    z = pruefen(tr, bg, jetzt)
    print(f"bayganyan: {len(bg)} Rennen gelesen; verglichen {z['verglichen']}, mit Abweichung {z['mit_abweichung']}, "
          f"AGF ergänzt {z['agf']}; Arten: {z['arten']}")
    for rid, v in sorted(tr["pruefung"].items()):
        if v["t"] == jetzt and not v["ok"]:
            print(" ", rid, "; ".join(v["abw"][:4]))
    if pfad_pc:
        agf = {}
        for r in tr["rennen"]:
            x = {str(p["nr"]): p["agf"] for p in r.get("p", []) if p.get("agfq") == "bg" and p.get("nr")}
            if x:
                agf[r["id"]] = x
        aus = {"stand": jetzt, "pruefung": tr["pruefung"], "agf": agf}
        pfad_pc.write_bytes(verschluesseln(json.dumps(aus, ensure_ascii=False, separators=(",", ":")), code))
        print("Geschrieben:", pfad_pc)
        return 0
    txt = json.dumps(tr, ensure_ascii=False, separators=(",", ":"))
    if pfad_bin:
        pfad_bin.write_bytes(verschluesseln(txt, code))
        print("Geschrieben:", pfad_bin)
    else:
        pfad_json.write_text(txt, encoding="utf-8")
        print("Geschrieben:", pfad_json)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
