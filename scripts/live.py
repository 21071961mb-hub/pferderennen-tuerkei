"""Ergebnisse während des Renntags (GitHub Actions, etwa alle 15 Minuten).

  python scripts/live.py modus --ereignis schedule     # entscheidet: voll | tipps | live | nichts (-> GITHUB_OUTPUT)
  SEITEN_CODE=... python scripts/live.py ergebnisse     # nur die gerade gelaufenen Rennen nachsehen

Ablauf in .github/workflows/aktuell.yml:
  voll   = der bisherige große Lauf (Programm, Ergebnisse der letzten Tage), höchstens alle ~3 Stunden
  live   = an einem Renntag wartet ein Rennen, dessen Start ≥ 20 Minuten vorbei ist, noch auf sein Ergebnis:
           nur die Ergebnisseite dieser Bahn (yenibeygir.com) bzw. dieses Rennens (deutscher-galopp.de) laden
  tipps  = ein Renntag liegt im Festschreib-Fenster (2 h bis 20 min vor seinem 1. Rennen) und hat noch keine Tipps:
           nur das Land dieses Renntags neu laden (aktuelle AGF), Tipps festschreiben, veröffentlichen
  nichts = kein Rennen wartet -> sofort fertig, kein Commit, keine Veröffentlichung

Übernommen werden nur endgültige Ergebnisse (Türkei: Ganyan-Ausschüttung steht da; Deutschland: „Status: Ergebnis“).
Steht die Reihenfolge schon da, das Ergebnis ist aber noch nicht endgültig, wird nur der Einlauf als „vorl“ gemerkt
(Seite zeigt „⏳ vorläufig“). Statistik, Modell und virtuelle Wetten nutzen ihn nie.
Klappt eine Seite nicht (Zeitüberschreitung, Netzfehler), wird sie am Ende der Runde ein 2. Mal geladen.
Festgeschriebene Tipps werden nie geändert (das macht wetten.py, hier wird nur gelesen und ausgewertet).
tjk.org wird nie abgerufen.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import de_aktuell  # noqa: E402
import tr_aktuell  # noqa: E402
from de_aktuell import entschluesseln, verschluesseln  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INHALT = ROOT / "online" / "inhalt"
TR_BIN, DE_BIN, HK_BIN = INHALT / "tr.bin", INHALT / "de.bin", INHALT / "hk.bin"
LAUF = INHALT / "lauf.json"     # unverschlüsselt, nur Zeitpunkte (kein Rennen, kein Name)
VOLL_ABSTAND = dt.timedelta(hours=2, minutes=45)


def jetzt_in(zone: str) -> dt.datetime:
    import zoneinfo
    return dt.datetime.now(zoneinfo.ZoneInfo(zone)).replace(tzinfo=None)


def utc_jetzt() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)


def lauf_lesen() -> dict:
    try:
        return json.loads(LAUF.read_text(encoding="utf-8"))
    except Exception:
        return {}


def lauf_schreiben(**werte) -> None:
    d = lauf_lesen()
    d.update(werte)
    LAUF.parent.mkdir(parents=True, exist_ok=True)
    LAUF.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _laden(pfad: Path, code: str) -> dict:
    if code and pfad.exists():
        try:
            return json.loads(entschluesseln(pfad.read_bytes(), code))
        except Exception as e:
            print("nicht lesbar:", pfad.name, e)
    return {"rennen": []}


def offene_hk(hk: dict, j_hk: dt.datetime) -> list[dict]:
    """Hongkong: heutige Rennen, deren Start 20 Minuten bis 5 Stunden vorbei ist und die noch kein Ergebnis haben."""
    out = []
    for r in hk.get("rennen", []):
        s = de_aktuell.start_zeit(r)
        if (not r.get("erg") and s is not None and r["d"] == j_hk.date().isoformat()
                and s + dt.timedelta(minutes=20) <= j_hk <= s + dt.timedelta(hours=5)):
            out.append(r)
    return out


def offene(tr: dict, de: dict, j_tr: dt.datetime, j_de: dt.datetime) -> tuple[list[dict], list[dict]]:
    return ([r for r in tr.get("rennen", []) if tr_aktuell.ist_offen(r, j_tr)],
            [r for r in de.get("rennen", []) if de_aktuell.ist_offen(r, j_de)])


def modus_bestimmen(ereignis: str, wunsch: str, lauf: dict, jetzt_utc: dt.datetime, n_offen: int, n_faellig: int = 0) -> tuple[str, str]:
    """(modus, grund). Von Hand gestartet -> wie gewünscht (Standard voll). Geplant -> voll, wenn der letzte
    volle Lauf ≥ 2 h 45 min her ist (oder unbekannt), sonst tipps, wenn ein Renntag im Festschreib-Fenster
    (2 h bis 20 min vor dem 1. Rennen) noch keine Tipps hat, sonst live, wenn ein Rennen wartet, sonst nichts."""
    if ereignis not in ("schedule", "push"):   # push = der PC hat pruef.bin hochgeladen (alle 30 Minuten, pünktlich)
        return (wunsch if wunsch in ("voll", "live", "tipps") else "voll"), "von Hand gestartet"
    try:
        letzter = dt.datetime.strptime(lauf.get("voll", ""), "%Y-%m-%d %H:%M UTC")
    except ValueError:
        letzter = None
    if letzter is None or jetzt_utc - letzter >= VOLL_ABSTAND:
        return "voll", f"letzter voller Lauf: {lauf.get('voll') or 'unbekannt'}"
    if n_faellig:
        return "tipps", f"{n_faellig} Renntag(e) jetzt festschreiben (2 h vor dem 1. Rennen)"
    if n_offen:
        return "live", f"{n_offen} Rennen warten auf ihr Ergebnis"
    return "nichts", "kein Rennen wartet auf ein Ergebnis"


NACHLAUF = dt.timedelta(minutes=40)   # Renntag-Wächter bleibt bis letzter Start + 40 Min offen


def _als_utc(lokal: dt.datetime, zone: str) -> dt.datetime:
    import zoneinfo
    return lokal.replace(tzinfo=zoneinfo.ZoneInfo(zone)).astimezone(dt.timezone.utc).replace(tzinfo=None)


VORLAUF = dt.timedelta(minutes=150)   # so früh vor dem ersten Start wird der Wächter gebraucht (Tipps ab 2 h vorher)


def waechter_noetig(plan: dict, jetzt_utc: dt.datetime) -> bool:
    """Soll jetzt ein Renntag-Wächter laufen? Ja während des Renntags und ab 2,5 h vor dem ersten Start."""
    if plan["zustand"] == "laeuft":
        return True
    return plan["zustand"] == "vor_start" and plan["erster_utc"] - jetzt_utc <= VORLAUF


def tagesplan(tr: dict, de: dict, jetzt_utc: dt.datetime, hk: dict | None = None) -> dict:
    """Für den Renntag-Wächter: heutige Starts (Türkei, Deutschland, Hongkong) in UTC.
    zustand: kein_renntag | vor_start | laeuft | vorbei;  offen = Rennen, die gerade auf ihr Ergebnis warten."""
    starts = []
    for daten, zone, mod in ((tr, "Europe/Istanbul", tr_aktuell), (de, "Europe/Berlin", de_aktuell),
                             (hk or {}, "Asia/Hong_Kong", de_aktuell)):
        heute = _als_lokal(jetzt_utc, zone).date().isoformat()
        for r in daten.get("rennen", []):
            s = mod.start_zeit(r)
            if s is not None and r.get("d") == heute:
                starts.append(_als_utc(s, zone))
    j_tr = _als_lokal(jetzt_utc, "Europe/Istanbul")
    j_de = _als_lokal(jetzt_utc, "Europe/Berlin")
    o_tr, o_de = offene(tr, de, j_tr, j_de)
    o_hk = offene_hk(hk or {}, _als_lokal(jetzt_utc, "Asia/Hong_Kong"))
    plan = {"offen": len(o_tr) + len(o_de) + len(o_hk), "erster": "", "letzter": "", "ende": ""}
    if not starts:
        plan["zustand"] = "kein_renntag"
        return plan
    erster, letzter = min(starts), max(starts)
    ende = letzter + NACHLAUF
    plan.update(erster_utc=erster, erster=erster.strftime("%H:%M"), letzter=letzter.strftime("%H:%M"), ende=ende.strftime("%H:%M"))
    if jetzt_utc < erster:
        plan["zustand"] = "vor_start"
    elif jetzt_utc <= ende or plan["offen"]:
        plan["zustand"] = "laeuft"
    else:
        plan["zustand"] = "vorbei"
    return plan


def _als_lokal(utc: dt.datetime, zone: str) -> dt.datetime:
    import zoneinfo
    return utc.replace(tzinfo=dt.timezone.utc).astimezone(zoneinfo.ZoneInfo(zone)).replace(tzinfo=None)


def cmd_tagesplan(a) -> int:
    code = os.environ.get("SEITEN_CODE", "")
    jetzt = utc_jetzt()
    plan = tagesplan(_laden(TR_BIN, code), _laden(DE_BIN, code), jetzt, _laden(HK_BIN, code))
    waechter = waechter_noetig(plan, jetzt)
    print(f"Renntag (UTC): {plan['zustand']}, erster Start {plan['erster'] or '-'}, letzter {plan['letzter'] or '-'}, "
          f"Wächter bis {plan['ende'] or '-'}, wartend {plan['offen']}, Wächter nötig: {'ja' if waechter else 'nein'}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"zustand={plan['zustand']}\noffen={plan['offen']}\nwaechter={int(waechter)}\n")
    return 0


def cmd_modus(a) -> int:
    code = os.environ.get("SEITEN_CODE", "")
    tr, de = _laden(TR_BIN, code), _laden(DE_BIN, code)
    o_tr, o_de = offene(tr, de, jetzt_in("Europe/Istanbul"), jetzt_in("Europe/Berlin"))
    o_hk = offene_hk(_laden(HK_BIN, code), jetzt_in("Asia/Hong_Kong"))
    modus, grund = modus_bestimmen(a.ereignis, a.wunsch, lauf_lesen(), utc_jetzt(), len(o_tr) + len(o_de) + len(o_hk), a.faellig)
    print(f"Modus: {modus} ({grund}); wartend: Türkei {len(o_tr)}, Deutschland {len(o_de)}, Hongkong {len(o_hk)}")
    for r in o_tr + o_de + o_hk:
        print("  wartet:", r.get("bn") or r.get("bahn"), "R" + str(r.get("nr")), r.get("z"))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"modus={modus}\nhk={len(o_hk)}\n")
    return 0


def cmd_ergebnisse(a) -> int:
    code = os.environ.get("SEITEN_CODE", "")
    if not code:
        print("Kein SEITEN_CODE – nichts zu tun.")
        return 0
    stempel = utc_jetzt().strftime("%Y-%m-%d %H:%M UTC")
    gesamt, vorl_gesamt = 0, 0
    for land, pfad, zone, fn in (("Türkei", TR_BIN, "Europe/Istanbul", tr_aktuell.live_ergebnisse),
                                 ("Deutschland", DE_BIN, "Europe/Berlin", de_aktuell.live_ergebnisse)):
        daten = _laden(pfad, code)
        if not daten.get("rennen"):
            print(f"{land}: keine Daten")
            continue
        jetzt = jetzt_in(zone)
        vorher = {r.get("id"): r.get("vorl") for r in daten["rennen"]}
        try:
            neu = fn(daten, jetzt)
        except Exception as e:  # ein Land stoppt das andere nicht
            print(f"{land}: Fehler {e}")
            continue
        n_vorl = sum(1 for r in daten["rennen"] if r.get("vorl") and not r.get("erg") and r.get("vorl") != vorher.get(r.get("id")))
        print(f"{land}: {len(neu)} Ergebnisse neu" + (f", {n_vorl} vorläufig (⏳)" if n_vorl else ""))
        vorl_gesamt += n_vorl
        if not neu and not n_vorl:
            continue
        log = daten.setdefault("live_log", {})
        for x in neu:
            log[x["id"]] = {"gefunden": stempel, "verz_min": x["verz_min"], "lauf": "live"}
        daten["live_log"] = {k: v for k, v in log.items() if v.get("gefunden", "") >= (jetzt.date() - dt.timedelta(days=7)).isoformat()}
        daten["live_stand"] = stempel
        pfad.write_bytes(verschluesseln(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), code))
        gesamt += len(neu)
    if gesamt:
        lauf_schreiben(live=stempel)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"neu={gesamt}\nvorl={vorl_gesamt}\n")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="was", required=True)
    m = sub.add_parser("modus")
    m.add_argument("--ereignis", default="schedule")
    m.add_argument("--wunsch", default="")
    m.add_argument("--faellig", type=int, default=0, help="Renntage im Festschreib-Fenster (wetten.py faellig)")
    sub.add_parser("ergebnisse")
    sub.add_parser("voll-gelaufen")
    sub.add_parser("tagesplan")
    a = ap.parse_args()
    if a.was == "tagesplan":
        return cmd_tagesplan(a)
    if a.was == "modus":
        return cmd_modus(a)
    if a.was == "voll-gelaufen":
        lauf_schreiben(voll=utc_jetzt().strftime("%Y-%m-%d %H:%M UTC"))
        return 0
    return cmd_ergebnisse(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
