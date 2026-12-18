"""Liest ein TJK-Ergebnis-PDF ("GunlukYarisSonuclari"), das du selbst bei tjk.org heruntergeladen hast.

Das PDF hat zwei Spalten pro Seite. Jedes Rennen beginnt mit "N. Koşu". Die Pferde stehen in der
Reihenfolge des Einlaufs. Für jedes Pferd gibt es eine Datenzeile
"4y d k 57,5 VATER-MUTTER  1.12.19 6,20 Yarım Boy" (Alter, Geschlecht, Farbe, Kilo, Abstammung,
Zeit, Ganyan, Abstand). Name, Startnummer, Jockey und Trainer stehen knapp darüber.

Braucht das Paket pdfplumber (pip install pdfplumber).
"""
from __future__ import annotations

import re

AUSRUESTUNG = {"KG", "K", "DB", "SK", "SKG", "GKR", "YP", "ÖG", "DS", "BB", "KT", "TB", "AP"}
ZEIT = re.compile(r"^\d\.\d\d\.\d\d$")
QUOTE = re.compile(r"^\d+,\d+$")
ALTER = re.compile(r"^(\d{1,2})y$")


def _fett(w):
    return "Kal" in w["fontname"] or "Bold" in w["fontname"]


def _zeit_s(t: str) -> float | None:
    m = re.match(r"^(\d)\.(\d\d)\.(\d\d)$", t or "")
    return int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3)) / 100 if m else None


def lies_ergebnis_pdf(pfad: str) -> dict:
    import pdfplumber

    rennen: list[dict] = []
    kopf_datum = kopf_bahn = None
    with pdfplumber.open(pfad) as pdf:
        for seite in pdf.pages:
            worte = seite.extract_words(extra_attrs=["size", "fontname"])
            mitte = seite.width / 2
            if kopf_datum is None:
                oben = [w for w in worte if w["top"] < 40]
                for w in oben:
                    if re.match(r"^\d{1,2}\.\d{1,2}\.\d{4}$", w["text"]):
                        kopf_datum = w["text"]
                txt = " ".join(w["text"] for w in sorted(oben, key=lambda w: w["x0"]))
                m = re.search(r"(\S+)\s+Hipodromu", txt)
                if m:
                    kopf_bahn = m.group(1)
            for links in (True, False):
                spalte = [w for w in worte if (w["x0"] < mitte - 5) == links and w["top"] > 38]
                _spalte_lesen(spalte, rennen)
    for r in rennen:
        for i, p in enumerate(r["pferde"], start=1):
            p["platz"] = i
    return {"datum": kopf_datum, "bahn": kopf_bahn, "rennen": rennen}


def _spalte_lesen(worte: list[dict], rennen: list[dict]) -> None:
    worte.sort(key=lambda w: (round(w["top"]), w["x0"]))
    koepfe = []
    for i, w in enumerate(worte):
        if w["text"] == "Koşu" and _fett(w) and w["size"] > 8.3:
            vor = [v for v in worte if abs(v["top"] - w["top"]) < 1.5 and v["x1"] <= w["x0"] + 1
                   and re.match(r"^\d+\.$", v["text"])]
            if vor:
                koepfe.append((w, int(vor[-1]["text"][:-1])))
    if not koepfe and not rennen:
        return
    k_x = koepfe[0][0]["x0"] if koepfe else rennen[-1]["_kx_rechts" if worte and worte[0]["x0"] > 290 else "_kx"]
    grenzen = [(k["top"], nr, k) for k, nr in koepfe]

    def block(top):
        akt = None
        for t, nr, k in grenzen:
            if top >= t - 12:
                akt = (nr, k)
        return akt

    for t, nr, k in grenzen:
        rennen.append(_kopf_lesen(worte, k, nr))
        rennen[-1]["_kx"] = k["x0"]

    def zeile(top, tol=1.6):
        return [w for w in worte if abs(w["top"] - top) <= tol]

    for w in worte:
        m = ALTER.match(w["text"])
        if not m or _fett(w) or w["size"] > 7.5:
            continue
        rel = w["x0"] - k_x
        if not (15 <= rel <= 30):
            continue
        t = w["top"]
        b = block(t)
        if b is None:
            if not rennen:
                continue
            r = rennen[-1]
        else:
            r = next(x for x in reversed(rennen) if x["nr"] == b[0])
        daten = sorted([v for v in zeile(t) if v["x0"] - k_x >= 15], key=lambda v: v["x0"])
        toks = [v["text"] for v in daten]
        if len(toks) < 5:
            continue
        p = {"alter": int(m.group(1)), "geschlecht": toks[1], "farbe": toks[2],
             "gewicht": float(toks[3].replace(",", ".")) if re.match(r"^\d+(,\d+)?$", toks[3]) else None}
        rest = daten[4:]
        abst, zeit, quote, abstand = [], None, None, []
        for v in rest:
            vr = v["x0"] - k_x
            if zeit is None and quote is None and ZEIT.match(v["text"]) and vr > 140:
                zeit = v["text"]
            elif quote is None and QUOTE.match(v["text"]) and vr > 160:
                quote = v["text"]
            elif zeit is None and quote is None and vr < 175:
                abst.append(v["text"])
            else:
                abstand.append(v["text"])
        p["abstammung"] = " ".join(abst)
        p["zeit"] = zeit
        p["zeit_s"] = _zeit_s(zeit)
        p["ganyan"] = float(quote.replace(",", ".")) if quote else None
        p["abstand"] = " ".join(abstand)
        name = [v for v in worte if _fett(v) and 6.6 <= v["size"] <= 7.4 and 15 <= v["x0"] - k_x <= 110
                and -19.5 <= v["top"] - t <= -4 and v["text"] not in AUSRUESTUNG
                and v["text"] == v["text"].upper() and not v["text"].startswith("(")]
        if name:  # nur die Zeile, die am besten passt (knapp 9 pt über der Datenzeile)
            beste = min(name, key=lambda v: abs(v["top"] - (t - 9)))["top"]
            name = [v for v in name if abs(v["top"] - beste) < 1.5]
        name.sort(key=lambda v: v["x0"])
        p["pferd"] = re.sub(r"\s+", " ", " ".join(v["text"] for v in name)).strip()
        nrw = [v for v in worte if _fett(v) and v["size"] > 7.6 and -5 <= v["x0"] - k_x <= 16
               and -14 <= v["top"] - t <= 2 and v["text"].isdigit()]
        nrw.sort(key=lambda v: abs(v["top"] - (t - 7)))
        p["nr"] = int(nrw[0]["text"]) if nrw else None
        jok = [v for v in worte if _fett(v) and v["size"] < 6.8 and 100 <= v["x0"] - k_x <= 150
               and -16 <= v["top"] - t <= -3]
        jok.sort(key=lambda v: abs(v["top"] - (t - 9)))
        p["jockey"] = jok[0]["text"] if jok else ""
        trn = [v for v in worte if not _fett(v) and 150 <= v["x0"] - k_x <= 200 and -16 <= v["top"] - t <= -3]
        trn.sort(key=lambda v: abs(v["top"] - (t - 9)))
        p["trainer"] = trn[0]["text"] if trn else ""
        ausr = [v["text"] for v in worte if v["text"] in AUSRUESTUNG and 15 <= v["x0"] - k_x <= 110
                and -20 <= v["top"] - t <= -3 and v not in name]
        p["ausruestung"] = " ".join(dict.fromkeys(ausr))
        r["pferde"].append(p)

    # Wettquoten-Zeile (GANYAN(4) :6,20 TL ...) und Son 800 je Rennen
    text_zeilen: dict[int, list] = {}
    for w in worte:
        text_zeilen.setdefault(round(w["top"]), []).append(w)
    for top in sorted(text_zeilen):
        txt = " ".join(v["text"] for v in sorted(text_zeilen[top], key=lambda v: v["x0"]))
        if "GANYAN(" in txt:
            b = block(top)
            r = next((x for x in reversed(rennen) if b and x["nr"] == b[0]), rennen[-1] if rennen else None)
            if r is not None:
                r["wetten"] = (r.get("wetten", "") + " " + txt).strip()
                m = re.search(r"Son 800\s*:\s*([\d.\-]+)", r["wetten"])
                if m:
                    r["son800"] = m.group(1).strip("-")


def _kopf_lesen(worte, k, nr):
    kx, kt = k["x0"], k["top"]
    nah = [w for w in worte if -16 <= w["top"] - kt <= 16 and w["x0"] >= kx - 12]
    zeit = next((w["text"] for w in nah if re.match(r"^\d\d\.\d\d$", w["text"]) and w["x0"] < kx + 15), "")
    dw = next((w for w in nah if re.match(r"^\d{3,4}m\.$", w["text"])), None)
    dist = int(dw["text"][:-2]) if dw else None
    dt_ = dw["top"] if dw else kt
    boden_w = [w for w in nah if _fett(w) and 6.6 <= w["size"] <= 7.4 and kx + 12 < w["x0"] < kx + 45
               and 3 <= w["top"] - dt_ <= 10 and not re.match(r"^\d", w["text"])]
    boden = " ".join(w["text"] for w in sorted(boden_w, key=lambda w: w["x0"]))
    kat = " ".join(w["text"] for w in sorted([w for w in nah if _fett(w) and 7.8 < w["size"] < 8.5
                                               and w["x0"] > kx + 12 and w["top"] < dt_ - 1], key=lambda w: w["x0"]))
    rekord = next((w["text"] for w in nah if ZEIT.match(w["text"]) and w["x0"] > kx + 200), "")
    return {"nr": nr, "zeit": zeit.replace(".", ":"), "kategorie": kat.rstrip(","), "distanz": dist,
            "boden": boden, "rekord": rekord, "pferde": []}


if __name__ == "__main__":
    import json
    import sys

    d = lies_ergebnis_pdf(sys.argv[1])
    for r in d["rennen"]:
        r.pop("_kx", None)
    print(json.dumps(d, ensure_ascii=False, indent=1))
