"""Gagnant-Modell in Python – genaue Übertragung von bewerte() aus seite/app.js (ohne Plackett-Luce-Simulation).

Wird für die virtuellen Wetten gebraucht (scripts/wetten.py): Tipps müssen VOR dem Rennen auf dem Server
festgeschrieben werden, die Seite rechnet aber erst im Browser. Damit beide gleich rechnen, prüft
tests/modell_vergleich.js + tests/test_modell.py die Siegchancen gegen app.js.

Wichtig für ehrliche Rückprüfung: Das Modell benutzt nur Läufe VOR dem Renntag (vorher()). Der Markt
(AGF/Ganyan) wird für Wetten NICHT benutzt (alpha = 100 %), weil die Schlussquoten erst beim Start feststehen
und ein am Vortag festgeschriebener Tipp sie nicht kennen kann.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict

STANDARD = {"wForm": 25, "wBox": 20, "wSpeed": 20, "wBoden": 15, "wPers": 20, "wGew": 10, "alpha": 50, "tau": 10}

# Protokoll der Modell-Änderungen (gleich in seite/app.js MODELLE). Jede Wette trägt "mv" = Version, mit der sie
# gerechnet wurde; die Rückprüfung zeigt die Versionen getrennt.
MODELL_VERSION = "3"
MODELL_VERSIONEN = [
    {"v": "1", "ab": "2026-12-18", "cfg": {"wForm": 25, "wBox": 20, "wSpeed": 20, "wBoden": 15, "wPers": 10, "wGew": 10, "alpha": 50, "tau": 6},
     "grund": "Ausgangsmodell"},
    {"v": "2", "ab": "2026-12-19", "cfg": dict(STANDARD),
     "grund": "Streuung tau 6 → 10, Jockey & Trainer 10 → 20: Log-Loss des Siegers in allen 4 getrennten Zeitabschnitten "
              "(bis 02/26, 03–05/26, 06–08/26, 09–12/26) besser, Tipp 1 gewinnt öfter (22,5–23,9 % → 22,9–25,1 %)"},
    {"v": "3", "ab": "2026-12-21", "cfg": dict(STANDARD),
     "grund": "Altılı (alle 3 Kupons): Modell 50 % + AGF 50 % (wenn die AGF vor dem Festschreiben da ist) und genaue statt gieriger "
              "Kupon-Aufteilung. Zuerst war 15 % Modell + 85 % AGF geplant (mehr Treffer, kleinere Auszahlungen); 50/50 ist ein "
              "Test, der auch Außenseiter mitnimmt. Das Modell allein ist bei Favoriten zu sicher (sagt 54 %, gewinnt 39 %). "
              "Rückprüfung 721 Altılı: 6/6 bei < 1.000 TL 5,4 % → 16,9 %, bei < 5.000 TL 14,0 % → 31,5 % "
              "(nur Test ab 09/26: 3,6 % → 13,3 % und 11,8 % → 27,7 %). Kleiner Kupon nur bei mindestens 10 % "
              "Trefferchance (schwächere Hälfte der Tage verlor 65 %). İkili ebenfalls 50 % Modell + 50 % AGF (ROI −36 % → −27 %; mit 15/85 ebenfalls −27 %). "
              "Neu: 3. Kupon unter 7.500 TL (Rückprüfung 6/6 30,2 %, ROI −22 %, nur dank zweier Riesentreffer; ohne sie −66 %). "
              "Gewinn auf Dauer weiter negativ."},
]


def clamp(x, a, b):
    return max(a, min(b, x))


def mean(a):
    return sum(a) / len(a) if a else None


def boden_buchst(b) -> str:
    b = (b or "").lower()
    if b.startswith(("sent", "kunst", "poly")):
        return "S"
    if b.startswith(("kum", "sand")):
        return "K"
    if b.startswith(("çim", "cim", "gras", "rasen")):
        return "Ç"
    return "?"


def platz_punkte(pl) -> float:
    return clamp(11 - pl, 1, 10)


# ------------------------------------------------------------------ Personen (wie app.js personZuordnung)
def _teile(k: str):
    k = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", k)).strip()
    if "." in k:
        a = [x.strip() for x in k.split(".") if x.strip()]
        return {"voll": False, "nach": a[-1] if a else "", "vor": a[:-1]}
    w = [x for x in k.split(" ") if x]
    return {"voll": True, "nach": w[-1] if w else "", "vor": w[:-1]}


def person_zuordnung(keys) -> dict:
    info, pro_nach = {}, defaultdict(list)
    for k in keys:
        t = _teile(k)
        info[k] = t
        pro_nach[t["nach"]].append(k)
    m = {}
    for k in keys:
        a = info[k]
        if a["voll"] or not a["vor"]:
            continue
        kand = []
        for c in pro_nach[a["nach"]]:
            b = info[c]
            if c == k or len(b["vor"]) != len(a["vor"]):
                continue
            if any(not b["vor"][i].startswith(a["vor"][i]) for i in range(len(a["vor"]))):
                continue
            if b["voll"] or len("".join(b["vor"])) > len("".join(a["vor"])):
                kand.append(c)
        voll = [c for c in kand if info[c]["voll"]]
        if len(voll) == 1:
            m[k] = voll[0]
        elif not voll and len(kand) == 1:
            m[k] = kand[0]
    for k in list(m):
        z, n = m[k], 0
        while z in m and n < 5:
            z = m[z]; n += 1
        m[k] = z
    return m


def personen_vereinheitlichen(rennen: list[dict]) -> None:
    for f in ("j", "t"):
        ks = {p[f] for r in rennen if r.get("land", "tr") == "tr" for p in r["p"] if p.get(f)}
        m = person_zuordnung(list(ks))
        for r in rennen:
            if r.get("land", "tr") != "tr":
                continue
            for p in r["p"]:
                if p.get(f) in m:
                    p[f] = m[p[f]]


# ------------------------------------------------------------------ Index
class Modell:
    """Baut wie app.js die Läufe je Pferd (LAEUFE) und je Person (PERS) aus allen gelaufenen Rennen R."""

    def __init__(self, rennen: list[dict], cfg: dict | None = None):
        self.cfg = dict(STANDARD, **(cfg or {}))
        self.laeufe: dict[str, list] = defaultdict(list)
        self.pers: dict[str, list] = defaultdict(list)
        s = n = 0
        for r in rennen:
            if not r.get("erg"):
                continue
            feldn = sum(1 for p in r["p"] if p.get("st") != "nichtstarter")
            n += feldn; s += 1
            for p in r["p"]:
                if p.get("st") == "nichtstarter" or p.get("pl") is None:
                    continue
                l = {"d": r["d"], "boden": r.get("boden"), "dist": r.get("dist"), "pl": p["pl"], "n": feldn, "zs": p.get("zs")}
                self.laeufe[p["id"]].append(l)
                for k in (p.get("j"), p.get("t")):
                    if k:
                        self.pers[k].append(l)
        for v in self.laeufe.values():
            v.sort(key=lambda l: l["d"])  # stabil wie Array.sort in V8 (TimSort)
        self.basis_sieg = s / n if n else 0.1
        # für schnelle Abfragen "vor Datum d": Personen nach Datum sortiert + Präfixsummen der Siege
        self._pers_idx = {}
        for k, v in self.pers.items():
            v2 = sorted(v, key=lambda l: l["d"])
            ds = [l["d"] for l in v2]
            siege, acc = [0], 0
            for l in v2:
                acc += 1 if l["pl"] == 1 else 0
                siege.append(acc)
            self._pers_idx[k] = (ds, siege)

    def vorher(self, pid, d):
        return [l for l in self.laeufe.get(pid, ()) if l["d"] < d]

    def quote_person(self, k, d):
        if not k or k not in self._pers_idx:
            return self.basis_sieg * 8 / 8
        import bisect
        ds, siege = self._pers_idx[k]
        i = bisect.bisect_left(ds, d)
        return (siege[i] + self.basis_sieg * 8) / (i + 8)

    def form_liste(self, p, r):
        out = []
        if p.get("form"):
            for m in re.finditer(r"([SKÇ])(\d)", p["form"]):
                out.append({"b": m.group(1), "pl": 10 if m.group(2) == "0" else int(m.group(2))})
        else:
            for l in self.vorher(p["id"], r["d"]):
                out.append({"b": boden_buchst(l["boden"]), "pl": l["pl"], "dist": l["dist"]})
        return out

    def bewerte(self, r: dict, alpha: float | None = None) -> list[dict]:
        """Siegchancen für ein Rennen. alpha in % (100 = nur Modell, ohne Markt). Gibt je Starter
        {"p", "kat", "score", "ko", "pModell", "pSieg"} zurück – Reihenfolge wie r["p"] ohne Nichtstarter."""
        cfg = self.cfg
        feld = [p for p in r["p"] if p.get("st") != "nichtstarter"]
        n = len(feld)
        bb = boden_buchst(r.get("boden"))
        kgs = [p["kg"] for p in feld if p.get("kg")]
        kg_m = mean(kgs)
        hps = [p["hp"] for p in feld if p.get("hp")]
        hp_m = mean(hps)
        zz = {}
        for p in feld:
            z = p.get("bz") or None
            for l in self.vorher(p["id"], r["d"]):
                if l["dist"] == r.get("dist") and boden_buchst(l["boden"]) == bb and l.get("zs") and (not z or l["zs"] < z):
                    z = l["zs"]
            zz[id(p)] = z
        zeiten = sorted(z for z in zz.values() if z)
        handikap = bool(re.search(r"handikap|ausgleich|handicap", (r.get("kat") or "") + " " + ((r.get("name") or "") if r.get("land") == "hk" else ""), re.I))  # wie app.js
        markt = [p["agf"] / 100 if p.get("agf") is not None else None for p in feld]
        markt_art = "AGF"
        if all(x is None for x in markt):
            markt = [1 / p["gy"] if p.get("gy") else None for p in feld]
            markt_art = "Ganyan"
            if all(x is None for x in markt):
                markt = [None] * n; markt_art = None
        ms = sum(x or 0 for x in markt)
        res = []
        for i, p in enumerate(feld):
            f = self.form_liste(p, r)
            neu = list(reversed(f[-3:]))
            if not neu:
                s_form = 5
            else:
                w = [0.5, 0.3, 0.2]
                sw = sum(w[k] for k in range(len(neu)))
                sv = sum(w[k] * platz_punkte(x["pl"]) for k, x in enumerate(neu))
                s_form = sv / sw
                if len(neu) >= 3 and neu[0]["pl"] < neu[1]["pl"] < neu[2]["pl"]:
                    s_form += 0.7
                if len(neu) >= 2 and neu[0]["pl"] > neu[1]["pl"] + 3:
                    s_form -= 0.5
            if p.get("kgs") is not None:
                if p["kgs"] > 90:
                    s_form -= 1.5
                elif p["kgs"] > 60:
                    s_form -= 0.8
            s_form = clamp(s_form, 1, 10)
            s_box = 6
            if p.get("box") and n > 1:
                rel = (p["box"] - 1) / (n - 1)
                d = r.get("dist")  # wie JS: fehlende Distanz -> weder <=1400 noch <=1900
                s_box = 9.5 - 5 * rel if d is not None and d <= 1400 else 8.5 - 3 * rel if d is not None and d <= 1900 else 7.5 - 1.5 * rel
            s_speed = 5
            z = zz[id(p)]
            if z and len(zeiten) > 1:
                rang = zeiten.index(z)
                s_speed = 10 - 5 * rang / (len(zeiten) - 1)
                if z - zeiten[0] > 3:
                    s_speed -= 1
            elif z:
                s_speed = 8
            auf_b = [x for x in f if x["b"] == bb]
            s_boden, ko = 5, False
            if auf_b:
                s_boden = mean([platz_punkte(x["pl"]) for x in auf_b])
                if len(auf_b) >= 2:
                    s_boden += 0.5
                if len(auf_b) >= 3 and all(x["pl"] >= 8 for x in auf_b):
                    ko = True
            auf_d = [l for l in self.vorher(p["id"], r["d"]) if l["dist"] is not None and r.get("dist") is not None
                     and abs(l["dist"] - r["dist"]) <= 200]
            if auf_d:
                s_boden = (s_boden * 2 + mean([platz_punkte(l["pl"]) for l in auf_d])) / 3
            s_boden = clamp(s_boden, 1, 10)
            qj = self.quote_person(p.get("j"), r["d"])
            qt = self.quote_person(p.get("t"), r["d"])
            s_pers = clamp(3 + 3.5 * ((qj + qt) / 2) / self.basis_sieg, 1, 10)
            s_gew = 6
            if p.get("kg") and kg_m:
                s_gew += (kg_m - p["kg"]) * 0.6
            if not handikap and p.get("hp") and hp_m:
                s_gew += (p["hp"] - hp_m) / 6
            s_gew = clamp(s_gew, 1, 10)
            kat = [s_form, s_box, s_speed, s_boden, s_pers, s_gew]
            gw = [cfg["wForm"], cfg["wBox"], cfg["wSpeed"], cfg["wBoden"], cfg["wPers"], cfg["wGew"]]
            sg = sum(gw) or 1
            score = 0 if ko else sum(x * g for x, g in zip(kat, gw)) * 10 / sg
            res.append({"p": p, "kat": kat, "score": score, "ko": ko,
                        "markt": ((markt[i] or 0.002) / ms) if ms else None})
        if not res:
            return res
        ex = [1e-4 if x["ko"] else math.exp(x["score"] / cfg["tau"]) for x in res]
        se = sum(ex)
        a = (cfg["alpha"] if alpha is None else alpha) / 100 if markt_art else 1
        pm = [e / se for e in ex]
        mix = [pm[i] ** a * ((x["markt"] or 1 / len(res)) ** (1 - a)) for i, x in enumerate(res)]
        sm = sum(mix)
        for i, x in enumerate(res):
            x["pModell"] = pm[i]
            x["pSieg"] = mix[i] / sm
        return res


# ------------------------------------------------------------------ Plackett-Luce, genau (keine Simulation)
def p_paar_sirasiz(p: list[float], i: int, j: int) -> float:
    """Chance, dass i und j die ersten beiden sind (Reihenfolge egal)."""
    return p[i] * p[j] / max(1e-12, 1 - p[i]) + p[j] * p[i] / max(1e-12, 1 - p[j])


def p_paar_sirali(p, i, j):
    return p[i] * p[j] / max(1e-12, 1 - p[i])


def p_dreier_sirali(p, i, j, k):
    return p[i] * p[j] / max(1e-12, 1 - p[i]) * p[k] / max(1e-12, 1 - p[i] - p[j])
