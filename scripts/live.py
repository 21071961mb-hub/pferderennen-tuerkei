"""Ergebnisse während des Renntags (GitHub Actions, etwa alle 15 Minuten).

  python scripts/live.py modus --ereignis schedule     # entscheidet: voll | live | nichts (-> GITHUB_OUTPUT)
  SEITEN_CODE=... python scripts/live.py ergebnisse     # nur die gerade gelaufenen Rennen nachsehen

Ablauf in .github/workflows/aktuell.yml:
  voll   = der bisherige große Lauf (Programm, Ergebnisse der letzten Tage), höchstens alle ~3 Stunden
  live   = an einem Renntag wartet ein Rennen, dessen Start ≥ 20 Minuten vorbei ist, noch auf sein Ergebnis:
           nur die Ergebnisseite dieser Bahn (yenibeygir.com) bzw. dieses Rennens (deutscher-galopp.de) laden
  nichts = kein Rennen wartet -> sofort fertig, kein Commit, keine Veröffentlichung

Übernommen werden nur endgültige Ergebnisse (Türkei: Ganyan-Ausschüttung steht da; Deutschland: „Status: Ergebnis“).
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
TR_BIN, DE_BIN = INHALT / "tr.bin", INHALT / "de.bin"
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


def offene(tr: dict, de: dict, j_tr: dt.datetime, j_de: dt.datetime) -> tuple[list[dict], list[dict]]:
    return ([r for r in tr.get("rennen", []) if tr_aktuell.ist_offen(r, j_tr)],
            [r for r in de.get("rennen", []) if de_aktuell.ist_offen(r, j_de)])


def modus_bestimmen(ereignis: str, wunsch: str, lauf: dict, jetzt_utc: dt.datetime, n_offen: int) -> tuple[str, str]:
    """(modus, grund). Von Hand gestartet -> wie gewünscht (Standard voll). Geplant -> voll, wenn der letzte
    volle Lauf ≥ 2 h 45 min her ist (oder unbekannt), sonst live, wenn ein Rennen wartet, sonst nichts."""
    if ereignis != "schedule":
        return (wunsch if wunsch in ("voll", "live") else "voll"), "von Hand gestartet"
    try:
        letzter = dt.datetime.strptime(lauf.get("voll", ""), "%Y-%m-%d %H:%M UTC")
    except ValueError:
        letzter = None
    if letzter is None or jetzt_utc - letzter >= VOLL_ABSTAND:
        return "voll", f"letzter voller Lauf: {lauf.get('voll') or 'unbekannt'}"
    if n_offen:
        return "live", f"{n_offen} Rennen warten auf ihr Ergebnis"
    return "nichts", "kein Rennen wartet auf ein Ergebnis"


def cmd_modus(a) -> int:
    code = os.environ.get("SEITEN_CODE", "")
    tr, de = _laden(TR_BIN, code), _laden(DE_BIN, code)
    o_tr, o_de = offene(tr, de, jetzt_in("Europe/Istanbul"), jetzt_in("Europe/Berlin"))
    modus, grund = modus_bestimmen(a.ereignis, a.wunsch, lauf_lesen(), utc_jetzt(), len(o_tr) + len(o_de))
    print(f"Modus: {modus} ({grund}); wartend: Türkei {len(o_tr)}, Deutschland {len(o_de)}")
    for r in o_tr + o_de:
        print("  wartet:", r.get("bn") or r.get("bahn"), "R" + str(r.get("nr")), r.get("z"))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"modus={modus}\n")
    return 0


def cmd_ergebnisse(a) -> int:
    code = os.environ.get("SEITEN_CODE", "")
    if not code:
        print("Kein SEITEN_CODE – nichts zu tun.")
        return 0
    stempel = utc_jetzt().strftime("%Y-%m-%d %H:%M UTC")
    gesamt = 0
    for land, pfad, zone, fn in (("Türkei", TR_BIN, "Europe/Istanbul", tr_aktuell.live_ergebnisse),
                                 ("Deutschland", DE_BIN, "Europe/Berlin", de_aktuell.live_ergebnisse)):
        daten = _laden(pfad, code)
        if not daten.get("rennen"):
            print(f"{land}: keine Daten")
            continue
        jetzt = jetzt_in(zone)
        try:
            neu = fn(daten, jetzt)
        except Exception as e:  # ein Land stoppt das andere nicht
            print(f"{land}: Fehler {e}")
            continue
        print(f"{land}: {len(neu)} Ergebnisse neu")
        if not neu:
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
            f.write(f"neu={gesamt}\n")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="was", required=True)
    m = sub.add_parser("modus")
    m.add_argument("--ereignis", default="schedule")
    m.add_argument("--wunsch", default="")
    sub.add_parser("ergebnisse")
    sub.add_parser("voll-gelaufen")
    a = ap.parse_args()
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
