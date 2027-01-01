"""US-Rennen von SportStatsAPI (Free-Zugang) holen: heutige Rennliste und Karten vor dem Rennen.

  SPORTSTATS_KEY=... python scripts/us_aktuell.py                      # -> daten/US/aktuell.json (nur PC/Vorschau)
  SPORTSTATS_KEY=... SEITEN_CODE=... python scripts/us_aktuell.py --bin us_privat/webseite/us.bin   # GitHub

Wird bei jedem Start von "Aktuelle Rennen" aufgerufen und macht je Tag (UTC) höchstens zweimal etwas:
  liste   ab 13:45 UTC: heutige Rennliste (für den ersten Start); mit US_ERGEBNISSE=1 auch Ergebnisse der letzten 3 Tage
  karten  ab 90 Minuten vor dem ersten US-Rennen: Pferde, Jockeys und Trainer der heutigen Karten
Der Stand (was erledigt ist, wie viele Abrufe heute schon waren) steht mit in der verschlüsselten Datei.
Die Webseite behält Karten ohne Ergebnis nur 3 Tage. Damit nichts verloren geht, kommt jede Karte zusätzlich in ein
Archiv im privaten Projekt (archiv/karten-JJJJ-MM.json.gz, neben webseite/). Es wird nie veröffentlicht und ist nicht mit dem
Zugangscode verschlüsselt, damit ein Codewechsel es nicht unlesbar macht.

Regeln des Anbieters (Nutzungsbedingungen und E-Mail vom 30.12.2026, https://sportstatsapi.com/legal/terms/):
  - 5 Abrufe je Minute, 100 je Tag; ab 1.1.2027 nur 30 je Tag. Nur privat und nicht kommerziell.
  - Wo Daten gezeigt werden: sichtbarer Link "Data: SportStatsAPI" auf https://sportstatsapi.com.
  - Die Datei gehört in ein PRIVATES Projekt (pferderennen-usa), auch verschlüsselt nicht in dieses öffentliche.
    Sie kommt erst beim Veröffentlichen verschlüsselt auf die Webseite (aktuell.yml, tuerkei.yml).
  - Gratis sind nur heutige und kommende Rennen. Ergebnisse (erst am nächsten Tag) kosten Geld und werden deshalb nicht
    abgefragt. Nur wenn Guthaben oder ein Abo da ist: Repository-Variable US_ERGEBNISSE=1.

Umrechnung: Distanz in Meter, Gewicht lb -> kg, Belag Dirt/Turf/All Weather -> Sand/Gras/Kunstbelag, Startzeit -> Ortszeit
der Bahn (r.tz). Startbox = "stall" des Anbieters, sonst angenommen gleich der Startnummer (in den USA üblich); bei gekoppelten
Pferden (1 und 1A) keine Box.
Auszahlungen gibt der Anbieter je 2 $ Einsatz an, gespeichert werden sie je 1 $ (wie Hongkong je HK$1).
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import re
import sys
import time
import zoneinfo
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import de_aktuell as de  # noqa: E402  (verschluesseln, alte_daten, slug)

ROOT = Path(__file__).resolve().parent.parent
URL = "https://api.sportstatsapi.com/api/v1/horse-racing/"
LINK = "https://sportstatsapi.com"
SEITE = 100          # Höchstzahl Zeilen je Abruf
PAUSE_S = 13         # 5 Abrufe je Minute erlaubt
MAX_ABRUFE = 28      # je Lauf
RESERVE = 14         # so viele Abrufe bleiben an jedem Tag für die Karten übrig
VERSUCHE = 3         # so oft wird eine Aufgabe je Tag höchstens versucht
LISTE_AB = dt.time(13, 45)                  # UTC; US-Ergebnisse sind laut Anbieter gewöhnlich bis 13:30 UTC da
VORLAUF = dt.timedelta(minutes=90)          # Karten so lange vor dem ersten Start (der PC startet nur alle 30 Minuten)
TAGE_ZURUECK = 3
OHNE_ERGEBNIS_TAGE = 3                      # Karten ohne Ergebnis so lange behalten
ARCHIV_TAGE = 365
LB_KG = 0.45359237
SCHLUESSEL = ("SPORTSTATS_KEY", "SPORTSTAT_KEY", "SPORTSTATY_KEY")

NY, CHI, DEN, PHX, LA = ("America/New_York", "America/Chicago", "America/Denver", "America/Phoenix", "America/Los_Angeles")
_ZONEN = {
    CHI: "fair grounds|oaklawn|delta downs|evangeline|louisiana downs|sam houston|lone star|retama|remington|will rogers|"
         "fair meadows|canterbury|prairie meadows|hawthorne|fairmount|fanduel|kentucky downs|ellis park|fonner|columbus races|"
         "ak-sar-ben|horsemen|legacy downs|gillespie|assiniboia",
    DEN: "sunland|zia park|ruidoso|albuquerque|downs at santa fe|sunray|arapahoe|wyoming|energy downs|sweetwater|century mile",
    PHX: "turf paradise|rillito",
    LA: "santa anita|del mar|golden gate|los alamitos|emerald downs|pleasanton|sacramento|cal expo|ferndale|fresno|santa rosa|"
        "grants pass|hastings",
}


class Stopp(Exception):
    """Weitere Abrufe sind sinnlos (Schlüssel falsch, Tagesgrenze erreicht)."""


class Obergrenze(Stopp):
    """Eigene Grenze je Lauf erreicht."""


class NichtImPlan(Exception):
    """Dieser Tag ist im Free-Zugang nicht enthalten."""


# ------------------------------------------------------------------ Umrechnen
def meter(s: str | None) -> int | None:
    """'6 1/2 Furlongs' -> 1308; '1 1/16 Miles' -> 1710; '1 Mile 70 Yards' -> 1673; '400 Yards' -> 366."""
    m = 0.0
    for ganz, bruch, einheit in re.findall(r"(\d+(?:\.\d+)?)?\s*(\d+/\d+)?\s*(furlong|mile|yard|f\b|m\b|y\b)", (s or "").lower()):
        if not (ganz or bruch):
            continue
        z, n = map(int, bruch.split("/")) if bruch else (0, 1)
        if not n:
            return None
        m += (float(ganz or 0) + z / n) * {"f": 201.168, "m": 1609.344, "y": 0.9144}[einheit[0]]
    return round(m) or None


def zahl(s) -> float | None:
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(s if s is not None else ""))
    return float(m.group(0).replace(",", "")) if m else None


def ganz(x):
    return int(x) if x is not None and float(x).is_integer() else x


def belag(surface: str | None, going: str | None = None) -> str | None:
    t = (surface or "").lower()
    b = ("Kunstbelag" if re.search(r"all.?weather|synthetic|tapeta|poly|awt", t) else "Gras" if "turf" in t or "grass" in t
         else "Sand" if "dirt" in t else None)
    return ", ".join(x for x in (b, (going or "").strip()) if x) or None


def zeit_s(s: str | None) -> float | None:
    m = re.fullmatch(r"(?:(\d+):)?(\d+(?:\.\d+)?)", str(s or "").strip())
    return round(int(m.group(1) or 0) * 60 + float(m.group(2)), 2) if m else None


_KURZ = {"nose": 0.05, "nse": 0.05, "sh": 0.1, "short head": 0.1, "hd": 0.2, "head": 0.2, "nk": 0.3, "neck": 0.3, "dh": 0.0}


def laengen(s) -> float | None:
    """Abstand zum Vordermann: '1 1/4' -> 1.25, 'neck' -> 0.3, unbekannt -> None."""
    t = re.sub(r"\s*(lengths?|l)$", "", str(s if s is not None else "").strip().lower())
    if t in _KURZ:
        return _KURZ[t]
    m = re.fullmatch(r"(\d+(?:\.\d+)?)?[\s-]*(?:(\d)/(\d))?", t)
    if not t or not m or m.group(3) == "0":
        return None
    return float(m.group(1) or 0) + (int(m.group(2)) / int(m.group(3)) if m.group(2) else 0)


def zone(bahn: str | None) -> str:
    t = (bahn or "").lower()
    return next((z for z, muster in _ZONEN.items() if re.search(muster, t)), NY)


def ortszeit(start_utc: str, bahn: str | None, renntag: str | None) -> tuple[str, str, str]:
    """(Datum, Uhrzeit, Zone) an der Bahn. Passt das Datum nicht zum Renntag, stimmt die Zone nicht -> weiter westlich suchen."""
    u = dt.datetime.fromisoformat(start_utc.replace("Z", "+00:00"))
    erste = zone(bahn)
    for z in (erste, CHI, DEN, LA):
        o = u.astimezone(zoneinfo.ZoneInfo(z))
        if not renntag or o.date().isoformat() == renntag:
            return o.date().isoformat(), o.strftime("%H:%M"), z
    o = u.astimezone(zoneinfo.ZoneInfo(erste))
    return o.date().isoformat(), o.strftime("%H:%M"), erste


def schluessel(x: dict) -> str:
    return str(x.get("code") or x.get("id") or "")


def rennen_von(p: dict) -> str:
    r = p.get("race")
    if isinstance(r, dict):
        r = schluessel(r)
    return str(p.get("race_code") or p.get("race_id") or r or "")


def _quote(x) -> float | None:
    q = zahl(x)
    return round(q / 2, 4) if q else None       # Anbieter: je 2 $ Einsatz


def pferd(p: dict) -> dict:
    nr = str(p.get("number") or "").strip()
    lb = zahl(p.get("weight_lbs") or p.get("weight"))
    e = p.get("result") or {}
    x = {"n": (p.get("horse_name") or "").strip(), "nr": int(nr) if nr.isdigit() else nr or None,
         "lb": ganz(lb), "kg": round(lb * LB_KG, 1) if lb else None,
         "j": ((p.get("jockey") or {}).get("name") or "").strip(), "t": ((p.get("trainer") or {}).get("name") or "").strip(),
         "a": ganz(zahl(p.get("age"))), "v": ((p.get("pedigree") or {}).get("sire") or "").strip(),
         "ml": (p.get("morning_line") or {}).get("decimal"), "pl": e.get("position"), "q": e.get("sp_decimal"),
         "zs": zeit_s(e.get("time")), "dh": 1 if e.get("dead_heat") else None, "_abt": e.get("distance"),
         "_pay": e.get("payouts") or None}
    box = zahl(p.get("stall")) or zahl(re.sub(r"\D", "", nr))
    x["box"] = ganz(box) if box else None
    if p.get("status") == "non_runner":
        x["st"] = "NS"
        x["pl"] = None
    elif not x["pl"] and (p.get("status") == "did_not_finish" or e.get("finish_code")):
        x["st"] = e.get("finish_code") or "DNF"
    return x


def rennen(r: dict) -> dict | None:
    """Rennen des Anbieters -> Format von de.bin/hk.bin. Ohne Startzeit oder Kennung: None."""
    k, u, m = schluessel(r), r.get("start_utc"), r.get("meeting") or {}
    if not k or not u:
        return None
    d, z, tz = ortszeit(u, m.get("name"), m.get("date"))
    name = (r.get("race_name") or "").strip()
    nr = re.match(r"race\s+(\d+)\b[\s:,-]*(.*)", name, re.I)
    rest = nr.group(2).strip() if nr else name
    kat = (r.get("race_type") or {}).get("label") or rest
    pf = [pferd(p) for p in r.get("runners") or [] if p.get("horse_name")]
    pf.sort(key=lambda p: (int(re.sub(r"\D", "", str(p["nr"] or "")) or 999), str(p["nr"])))
    if any(isinstance(p["nr"], str) for p in pf):    # gekoppelte Pferde (1/1A): Startnummer ist dann nicht die Box
        for p in pf:
            p["box"] = None
    quoten: dict[str, list] = {}
    kum: float | None = 0.0
    for p in sorted((p for p in pf if p["pl"]), key=lambda p: p["pl"]):
        a = laengen(p["_abt"]) if p["pl"] > 1 else 0.0
        kum = kum + a if kum is not None and a is not None else None
        p["ab"] = round(kum, 2) if kum is not None else None
    for p in pf:
        pay = p.pop("_pay") or {}
        p.pop("_abt")
        for art, feld in (("sieg", "win"), ("platz", "place"), ("show", "show")):
            q = _quote(pay.get(feld))
            if q:
                quoten.setdefault(art, []).append([str(p["nr"]), q])
    fertig = bool(r.get("results_final")) and any(p["pl"] == 1 for p in pf)
    sieger = next((p for p in pf if p["pl"] == 1), {})
    x = {"id": "US-" + k, "u": u, "d": d, "z": z, "tz": tz, "bahn": m.get("name") or "?", "b": de.slug(m.get("name") or "unbekannt"),
         "nr": int(nr.group(1)) if nr else None, "name": rest if rest.lower() != kat.lower() else None, "kat": kat,
         "dist": meter(r.get("distance")), "boden": belag(r.get("surface"), m.get("going")), "preis": ganz(zahl(r.get("purse"))),
         "zeit_s": sieger.get("zs"), "quoten": quoten or None, "src": LINK, "soll": r.get("runners_count")}
    x = {a: b for a, b in x.items() if b not in (None, "", [], {})}
    x["erg"] = 1 if fertig else 0
    x["p"] = [{a: b for a, b in p.items() if b not in (None, "")} for p in pf]
    return x


def zusammen(alt: dict | None, neu: dict) -> dict:
    """Neuer Stand gewinnt; Angaben, die nur die alte Karte hatte, bleiben. Endgültige Ergebnisse gehen nie verloren."""
    if not alt:
        return neu
    if alt.get("erg") and not neu.get("erg"):
        return alt
    frueher = {de.slug(p["n"]): p for p in alt["p"]}
    jetzt = {de.slug(p["n"]): p for p in neu["p"]}
    out = {**alt, **neu}
    pf = []
    for k, p in jetzt.items():
        a = dict(frueher.get(k, {}))
        if p.get("pl"):
            a.pop("st", None)
        pf.append({**a, **p})
    if len(jetzt) < max(1, neu.get("soll") or 0):     # Antwort unvollständig: alte Pferde behalten
        pf += [p for k, p in frueher.items() if k not in jetzt]
    out["p"] = pf
    return out


# ------------------------------------------------------------------ Abrufen
class Api:
    def __init__(self, key: str, get=None, schlaf=time.sleep):
        if get is None:
            import requests
            get = requests.get
        self.key, self.get, self.schlaf, self.abrufe, self.rest = key, get, schlaf, 0, None
        self.grenze = MAX_ABRUFE

    def seite(self, art: str, filter_: dict, offset: int) -> dict:
        for versuch in range(3):
            if self.abrufe >= self.grenze:
                raise Obergrenze(f"Obergrenze von {self.grenze} Abrufen erreicht")
            if self.abrufe:
                self.schlaf(PAUSE_S)
            self.abrufe += 1
            try:
                a = self.get(URL + art, params={"region": "usa", **filter_, "limit": SEITE, "offset": offset},
                             headers={"Authorization": f"Bearer {self.key}"}, timeout=40)
            except OSError as e:       # requests-Fehler sind OSError; nur die Art nennen
                if versuch == 2:
                    raise RuntimeError(f"keine Verbindung ({type(e).__name__})")
                continue
            self.rest = a.headers.get("X-Quota-Remaining", self.rest)
            try:
                j = a.json()
            except ValueError:
                j = {}
            fehler = j.get("error") if isinstance(j, dict) else None
            code = str(fehler.get("code", "")) if isinstance(fehler, dict) else ""
            if a.status_code == 200 and isinstance(j, dict) and isinstance(j.get("data"), list):
                return j
            if a.status_code in (401, 402):
                raise Stopp("Der Schlüssel für SportStatsAPI wird nicht angenommen. Bitte Secret prüfen.")
            if a.status_code == 403:
                raise NichtImPlan(code or "403")
            if a.status_code == 429 and "QUOTA" in code:
                raise Stopp("Tagesgrenze des Free-Zugangs erreicht")
            if a.status_code == 429:
                w = a.headers.get("Retry-After", "60")
                self.schlaf(min(int(w) if w.isdigit() else 60, 90))
                continue
            if a.status_code < 500 and a.status_code != 200:
                raise RuntimeError(f"Antwort {a.status_code} {code}")
        raise RuntimeError("Dienst antwortet nicht richtig")

    def seiten(self, art: str, **filter_):
        n = 0
        while True:
            j = self.seite(art, filter_, n)
            teil = j["data"]
            n += len(teil)
            yield teil
            gesamt = (j.get("meta") or {}).get("total")
            if not teil or (n >= gesamt if isinstance(gesamt, int) and gesamt else len(teil) < SEITE):
                return

    def rennen(self, tag: str) -> list[dict]:
        return [r for teil in self.seiten("races", date=tag) for r in teil]

    def pferde_dazu(self, liste: list[dict]) -> None:
        """Hängt die Pferde an die übergebenen Rennen (Rohformat)."""
        nach = {str(r[k]): r for r in liste for k in ("id", "code") if r.get(k)}
        for r in liste:
            r["runners"] = []
        for i in range(0, len(liste), 100):
            for teil in self.seiten("runners", race_id=",".join(schluessel(r) for r in liste[i:i + 100]), form="false"):
                passend = 0
                for p in teil:
                    r = nach.get(rennen_von(p))
                    if r is not None:
                        r["runners"].append(p)
                        passend += 1
                if teil and not passend:
                    raise RuntimeError("Pferde passen zu keinem Rennen; Felder: " + ", ".join(sorted(teil[0])))


# ------------------------------------------------------------------ Ablauf
def tagesgrenze(tag: dt.date) -> int:
    """Einen Abruf unter der Grenze des Free-Zugangs bleiben."""
    return 99 if tag < dt.date(2027, 1, 1) else 29


def tageszaehler(daten: dict, tag: dt.date) -> dict:
    z = daten.get("zaehler") or {}
    return z if z.get("tag") == tag.isoformat() else {"tag": tag.isoformat(), "abrufe": 0, "fertig": {}, "versuche": {}}


def mit_ergebnissen() -> bool:
    """Ergebnisse sind kostenpflichtig: nur abfragen, wenn ausdrücklich eingeschaltet."""
    return os.environ.get("US_ERGEBNISSE", "").strip() == "1"


def erster_start(daten: dict, tag: dt.date) -> dt.datetime | None:
    t = tag.isoformat()
    starts = [r["u"] for r in daten.get("rennen", []) + daten.get("plan", []) if r.get("d") == t and r.get("u")]
    return dt.datetime.fromisoformat(min(starts).replace("Z", "+00:00")) if starts else None


def faellig(daten: dict, zaehler: dict, jetzt: dt.datetime) -> str | None:
    """Was ist jetzt zu tun: liste, karten oder nichts (None)?"""
    if jetzt.time() < LISTE_AB:
        return None
    def offen(was):
        return was not in zaehler["fertig"] and zaehler["versuche"].get(was, 0) < VERSUCHE
    if offen("liste"):
        return "liste"
    start = erster_start(daten, jetzt.date())
    return "karten" if start and jetzt >= start - VORLAUF and offen("karten") else None


def einsortieren(daten: dict, roh: list[dict], heute: str) -> int:
    """Rennen mit Pferden kommen in "rennen", kommende ohne Pferde nur in "plan" (Startzeiten)."""
    bestand = {r["id"]: r for r in daten.get("rennen", [])}
    plan = {r["id"]: r for r in daten.get("plan", [])}
    n = 0
    for x in filter(None, map(rennen, roh)):
        if x["p"]:
            neu = zusammen(bestand.get(x["id"]), x)
            n += neu != bestand.get(x["id"])
            bestand[x["id"]] = neu
            plan.pop(x["id"], None)
        elif x["id"] not in bestand and x["d"] >= heute:
            plan[x["id"]] = {k: x[k] for k in ("id", "u", "d", "z", "tz", "bahn", "b", "nr") if k in x}
    h = dt.date.fromisoformat(heute)
    alt_erg, alt_karte = (h - dt.timedelta(days=ARCHIV_TAGE)).isoformat(), (h - dt.timedelta(days=OHNE_ERGEBNIS_TAGE)).isoformat()
    daten["rennen"] = sorted((r for r in bestand.values() if r["d"] >= (alt_erg if r.get("erg") else alt_karte)),
                             key=lambda r: (r["d"], r["b"], r.get("nr") or 0, r["u"]))
    daten["plan"] = sorted((r for r in plan.values() if r["d"] >= heute), key=lambda r: (r["u"], r["id"]))
    return n


def sammle(api: Api, daten: dict, heute: dt.date, tage: list[int], brauche) -> bool:
    """Holt Rennlisten (Abstand zu heute in UTC-Tagen) und die Pferde der Rennen, die brauche(Rennen) verlangt. True = alles gelesen."""
    ok, roh = True, []
    for i in tage:
        tag = (heute + dt.timedelta(days=i)).isoformat()
        try:
            liste = api.rennen(tag)
            for r in liste:
                r.pop("runners", None)      # Pferde kommen nur über den eigenen Abruf, vollständig
            roh += liste
            fertig = {r["id"] for r in daten.get("rennen", []) if r.get("erg")}
            holen = [r for r in liste if (x := rennen(r)) and x["id"] not in fertig and brauche(x, r)]
            print(f"{tag} (UTC): {len(liste)} Rennen, Pferde nötig für {len(holen)}")
            api.pferde_dazu(holen)
            if i < 0 and holen:
                daten.pop("erg_gesperrt", None)
        except NichtImPlan as e:
            print(f"::warning::{tag}: im Free-Zugang nicht enthalten ({e})")
            if i < 0:
                daten["erg_gesperrt"] = heute.isoformat()
        except Stopp as e:
            print(f"::warning::{tag}: {e}")
            ok = False
            break
        except RuntimeError as e:
            print(f"::warning::{tag}: {e}")
            ok = False
    n = einsortieren(daten, roh, heute.isoformat())
    print(f"{n} Rennen neu oder geändert, {api.abrufe} Abrufe, heute noch frei: {api.rest or 'unbekannt'}")
    return ok


def lauf(daten: dict, uhr, neue_api, alles: bool = False) -> bool:
    """Erledigt, was fällig ist. True, wenn sich die Datei geändert hat."""
    getan, zuletzt = False, None
    heute = uhr().date()
    hs = heute.isoformat()
    while True:
        z = tageszaehler(daten, heute)
        was = "alles" if alles else faellig(daten, z, uhr())
        if was is None or was == zuletzt:
            if not getan:
                print(f"USA: nichts fällig (erster Start heute: {erster_start(daten, heute) or 'noch unbekannt'}).")
            return getan
        frei = tagesgrenze(heute) - z["abrufe"] - (0 if was == "karten" else RESERVE)
        if frei <= 0:
            print(f"::warning::USA {was}: Tagesgrenze erreicht, heute keine weiteren Abrufe")
            return getan
        api = neue_api()
        api.grenze = min(MAX_ABRUFE, frei)
        print(f"USA fällig: {was} (höchstens {api.grenze} Abrufe)")
        # Nur Tage abfragen, an denen noch ein Ergebnis fehlt (spart Abrufe); die heutige UTC-Liste enthält auch die
        # Abendrennen von gestern.
        fehlt = {r["u"][:10] for r in daten.get("rennen", []) if not r.get("erg")}
        bezahlt = mit_ergebnissen()
        rueck = [-i for i in range(1, TAGE_ZURUECK + 1) if bezahlt and (heute - dt.timedelta(days=i)).isoformat() in fehlt]
        def gelaufen(x, r):
            return bezahlt and x["d"] < hs and (r.get("results_final") or r.get("status") == "FT")
        if was == "liste":
            ok = sammle(api, daten, heute, [0] + rueck, gelaufen)
        elif was == "karten":
            ok = sammle(api, daten, heute, [0, 1], lambda x, r: x["d"] == hs)
        else:
            ok = sammle(api, daten, heute, [0, 1] + ([-1, -2, -3] if bezahlt else []), lambda x, r: x["d"] == hs or gelaufen(x, r))
        z["abrufe"] += api.abrufe
        z["versuche"][was] = z["versuche"].get(was, 0) + 1
        if ok:
            z["fertig"][was] = uhr().strftime("%H:%M UTC")
        daten.update(zaehler=z, stand=uhr().strftime("%Y-%m-%d %H:%M UTC"), quelle="SportStatsAPI", link=LINK, zone=NY, waehrung="$",
                     ergebnisse=1 if bezahlt else 0)
        getan = True
        if alles or not ok:
            return getan
        zuletzt = was


def archivieren(daten: dict, ordner: Path) -> int:
    """Karten (Rennen mit Pferden) ins Monatsarchiv übernehmen; die neueste Fassung gewinnt. Gibt die Zahl neuer oder geänderter Rennen zurück."""
    je_monat: dict[str, list[dict]] = {}
    for r in daten.get("rennen", []):
        if r.get("p") and r.get("d"):
            je_monat.setdefault(r["d"][:7], []).append(r)
    n = 0
    for monat, liste in sorted(je_monat.items()):
        pfad = ordner / f"karten-{monat}.json.gz"
        alt = json.loads(gzip.decompress(pfad.read_bytes())) if pfad.exists() else {"rennen": []}
        bestand = {r["id"]: r for r in alt.get("rennen", [])}
        neu = sum(1 for r in liste if bestand.get(r["id"]) != r)
        if not neu:
            continue
        bestand.update((r["id"], r) for r in liste)
        rennen_ = sorted(bestand.values(), key=lambda r: (r["d"], r["b"], r.get("nr") or 0, r["u"]))
        txt = json.dumps({"quelle": "SportStatsAPI", "link": LINK, "monat": monat, "rennen": rennen_}, ensure_ascii=False, separators=(",", ":"))
        ordner.mkdir(parents=True, exist_ok=True)
        tmp = pfad.with_name(pfad.name + ".tmp")
        tmp.write_bytes(gzip.compress(txt.encode("utf-8"), mtime=0))
        tmp.replace(pfad)
        n += neu
    return n


def main(argv=None, neue_api=None, uhr=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=str(ROOT / "daten" / "US" / "aktuell.json"))
    ap.add_argument("--bin", default=None, help="verschlüsselte Ausgabe (braucht SEITEN_CODE)")
    ap.add_argument("--alles", action="store_true", help="sofort alles holen, nicht nur was fällig ist")
    ap.add_argument("--archiv", default=None, help="Ordner für das Kartenarchiv (Standard mit --bin: archiv/ neben webseite/)")
    a = ap.parse_args(argv)
    code = os.environ.get("SEITEN_CODE", "")
    key = next((os.environ[k].strip() for k in SCHLUESSEL if os.environ.get(k, "").strip()), "")
    if not (key or neue_api):
        print("::notice::USA: kein Schlüssel für SportStatsAPI hinterlegt – übersprungen.")
        return 0
    pfad_json, pfad_bin = Path(a.json), Path(a.bin) if a.bin else None
    if pfad_bin and not code:
        print("Kein SEITEN_CODE – die verschlüsselte Datei wird nicht geschrieben.")
        return 0
    daten = de.alte_daten(pfad_json, pfad_bin, code)
    geaendert = lauf(daten, uhr or (lambda: dt.datetime.now(dt.timezone.utc)), neue_api or (lambda: Api(key)), a.alles)
    if geaendert:
        txt = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
        ziel = pfad_bin or pfad_json
        ziel.parent.mkdir(parents=True, exist_ok=True)
        tmp = ziel.with_name(ziel.name + ".tmp")
        tmp.write_bytes(de.verschluesseln(txt, code) if pfad_bin else txt.encode("utf-8"))
        tmp.replace(ziel)
        erg = sum(1 for r in daten["rennen"] if r.get("erg"))
        print(f"Geschrieben: {ziel.name} – {len(daten['rennen'])} Rennen, davon {erg} mit Ergebnis")
    archiv = Path(a.archiv) if a.archiv else (pfad_bin.parent.parent / "archiv" if pfad_bin else None)
    if archiv:
        try:
            print(f"Archiv: {archivieren(daten, archiv)} Karten neu oder geändert ({archiv.name}/)")
        except (OSError, ValueError) as e:      # das Archiv darf den Abruf nie blockieren
            print(f"::warning::USA-Archiv nicht geschrieben: {e}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"neu={int(geaendert)}\n")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
