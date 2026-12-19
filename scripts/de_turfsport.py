"""Älteres Deutschland-Archiv von turfsport.de (für die Zeit VOR dem Ergebnis-Archiv von deutscher-galopp.de).

  SEITEN_CODE=... python scripts/de_turfsport.py --bin online/inhalt/de.bin --von 2025-12-19 --bis 2026-07-22

Warum turfsport.de? deutscher-galopp.de zeigt frei nur ca. 5 Monate Ergebnisse; ältere Renntage sind dort nur über
einen JavaScript-Kalender erreichbar. turfsport.de hat einen Tageskalender (/pferderennen/kalender/JJJJ-MM-TT/)
und Rennseiten mit festem Muster. robots.txt (User-agent: *) sperrt nur /wp-admin/ – geprüft am 19.12.2026.
Kein Login. Langsam: eine Seite alle 3 Sekunden (holen() aus de_aktuell).

Übernommen werden nur Rennen mit „Endgültiges Ergebnis“. Kennung: TS-<bahn>-<JJJJMMTT>-<nr>.
Felder wie bei deutscher-galopp.de; es fehlen nur Abstände, Gewinnsumme je Pferd und Rennzeit.
Vorhandene Rennen (gleiches Datum, gleiche Bahn, gleiche Nummer – egal aus welcher Quelle) werden nie ersetzt.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html as htmlmod
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import de_aktuell as de  # noqa: E402
from de_archiv import schreiben  # noqa: E402

BASIS = "https://turfsport.de"


def _txt(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _zahl(s: str) -> float | None:
    s = (s or "").replace(".", "").replace(",", ".").strip()
    try:
        return float(s)
    except ValueError:
        return None


def renntage_am(html: str, datum: str) -> list[str]:
    """Tageskalender -> Bahn-Slugs der deutschen Renntage an diesem Datum."""
    return sorted(set(re.findall(r"/pferderennen/galopprennen/deutschland/([a-z0-9-]+)/" + datum + "/", html)))


def rennnummern(html: str, bahn: str, datum: str) -> list[int]:
    return sorted({int(x) for x in re.findall(rf"/galopprennen/deutschland/{bahn}/{datum}/rennen-(\d+)/", html)})


def lies_rennen(html: str, bahn: str, datum: str, nr: int, url: str) -> dict | None:
    """Rennseite -> Rennen im Format von de.bin, nur mit endgültigem Ergebnis (sonst None)."""
    erg = re.search(r'galopp-ergebnis__status[^"]*"[^>]*>\s*([^<]+?)\s*</span>\s*<strong>([^<]+)</strong>', html)
    if not erg or "Endgültig" not in erg.group(1):
        return None
    einlauf = [int(x) for x in re.findall(r"\d+", erg.group(2))]
    kopf = re.search(r'class="portal-racecard__head">(.*?)class="portal-runners-wrap"', html, re.S)
    if not kopf or not einlauf:
        return None
    k = kopf.group(1)

    def meta(name):
        m = re.search(rf'portal-racecard__meta--{name}">([^<]*)<', k)
        return _txt(m.group(1)) if m else ""

    ort = re.search(r'portal-racecard__eyebrow">.*?Deutschland · ([^<]+)</p>', k, re.S)
    r = {"bahn": _txt(ort.group(1)) if ort else bahn.title(),
         "name": _txt((re.search(r'portal-racecard__heading">(.*?)</h1>', k, re.S) or [None, ""])[1]),
         "kat": meta("classification"), "d": datum, "status": "Ergebnis", "erg": 1, "nr": nr, "src": url,
         "id": f"TS-{bahn}-{datum.replace('-', '')}-{nr}", "q_quelle": "turfsport.de"}
    z = re.search(r'portal-racecard__time">(\d{1,2}:\d\d)<', k)
    if z:
        r["z"] = z.group(1)
    d = _zahl(meta("distance").replace("m", ""))
    if d:
        r["dist"] = int(d)
    p = _zahl(meta("prize").replace("€", ""))
    if p:
        r["preis"] = int(p)
    boden = meta("ground").replace("Boden:", "").strip()
    if boden:
        r["boden"] = boden
    # Toto-Auszahlungen (zu 1 €)
    q = {}
    for name, wert in re.findall(r'galopp-ergebnis__auszahlung">\s*<span>([^<]+)</span>\s*<strong>([^<]+)</strong>', html):
        werte = [_zahl(x) for x in wert.split("/")]
        werte = [w for w in werte if w is not None]
        key = {"Sieg": "sieg", "Platz": "platz", "Zweierwette": "zweier", "Dreierwette": "dreier",
               "Platz-Zwilling-Wette": "zwilling", "Viererwette": "vierer"}.get(name.strip())
        if key and werte:
            q[key] = werte if key in ("platz", "zwilling") else werte[0]
    if q:
        r["quoten"] = q
    pferde = []
    for row in re.findall(r"<tr data-starter-no=.*?</tr>", html, re.S):
        row = re.split(r'<div class="portal-history', row)[0]
        snr = re.search(r'data-starter-no="(\d+)"', row)
        name = re.search(r"portal-profillink--horse[^>]*><strong>([^<]+)</strong>", row)
        if not snr or not name:
            continue
        x = {"n": _txt(name.group(1)), "nr": int(snr.group(1))}
        box = re.search(r"Box:\s*(\d+)", row)
        if box:
            x["box"] = int(box.group(1))
        jo = re.search(r'portal-runners__jockey">(.*?)</td>', row, re.S)
        if jo:
            j = re.search(r"<b>J:</b>(.*?)</span>", jo.group(1), re.S)
            if j:
                x["j"] = _txt(j.group(1))
            kg = re.search(r"([\d,]+)\s*kg", jo.group(1))
            if kg:
                x["kg"] = _zahl(kg.group(1))
        tr = re.search(r'portal-runners__trainer">(.*?)</td>', row, re.S)
        if tr:
            t = re.search(r"<b>T:</b>(.*?)</span>", tr.group(1), re.S)
            o = re.search(r"<b>B:</b>(.*?)</span>", tr.group(1), re.S)
            if t:
                x["t"] = _txt(t.group(1))
            if o:
                x["o"] = _txt(o.group(1))
        qu = re.search(r"<strong data-live-quote>([^<]+)</strong>", row)
        if qu and _zahl(qu.group(1)):
            x["q"] = _zahl(qu.group(1))
        if x["nr"] in einlauf:
            x["pl"] = einlauf.index(x["nr"]) + 1
        pferde.append(x)
    if not pferde or not any(x.get("pl") == 1 for x in pferde):
        return None
    r["p"] = sorted(pferde, key=lambda x: x.get("pl") or 99)
    r["b"] = de.slug(r["bahn"])
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True)
    ap.add_argument("--von", required=True)
    ap.add_argument("--bis", required=True)
    ap.add_argument("--max", type=int, default=3000, help="höchstens so viele Seiten")
    a = ap.parse_args()
    code = os.environ.get("SEITEN_CODE", "")
    if not code:
        print("Kein SEITEN_CODE – nichts geschrieben.")
        return 1
    pfad = Path(a.bin)
    alt = de.alte_daten(Path("-"), pfad, code)
    if not alt.get("rennen"):
        print("de.bin nicht lesbar – Abbruch, damit nichts überschrieben wird.")
        return 1
    da = {(r.get("d"), r.get("b"), r.get("nr")) for r in alt["rennen"] if r.get("erg")}
    tag, bis = dt.date.fromisoformat(a.von), dt.date.fromisoformat(a.bis)
    neue, seiten, fehler = {}, 0, 0
    while tag <= bis and seiten < a.max:
        d = tag.isoformat()
        try:
            bahnen = renntage_am(de.holen(f"{BASIS}/pferderennen/kalender/{d}/"), d)
            seiten += 1
        except Exception as e:
            print("  Kalender", d, e); fehler += 1; tag += dt.timedelta(days=1); continue
        for bahn in bahnen:
            try:
                tag_html = de.holen(f"{BASIS}/pferderennen/galopprennen/deutschland/{bahn}/{d}/rennen-1/")
                seiten += 1
            except Exception as e:
                print("  Renntag", bahn, d, e); fehler += 1; continue
            nrn = rennnummern(tag_html, bahn, d) or [1]
            for nr in nrn:
                url = f"{BASIS}/pferderennen/galopprennen/deutschland/{bahn}/{d}/rennen-{nr}/"
                try:
                    h = tag_html if nr == 1 else de.holen(url)
                    seiten += nr != 1
                    r = lies_rennen(h, bahn, d, nr, url)
                except Exception as e:
                    print("  übersprungen:", url, e); fehler += 1; continue
                if not r:
                    print("  ohne endgültiges Ergebnis:", url); continue
                if (r["d"], r["b"], r["nr"]) in da:
                    continue
                neue[r["id"]] = r
                print(f"  {d} {r['bahn']} R{nr}: {len(r['p'])} Pferde")
                if len(neue) % 25 == 0:
                    print("  Zwischenstand gespeichert:", schreiben(pfad, code, neue), "neue Rennen")
        tag += dt.timedelta(days=1)
    dazu = schreiben(pfad, code, neue)
    print(f"Fertig bis {tag - dt.timedelta(days=1)}: {len(neue)} Rennen gelesen, {dazu} neu in {pfad.name}, "
          f"{seiten} Seiten, {fehler} Fehler")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
