"""Alle türkischen Rennen laden, wie die Seite sie sieht: Jahres-Archiv + aktuelle Rennen (yenibeygir.com).

Quelle je nach Ort:
  PC:             daten/TR_AKTUELL/archiv_roh.json + daten/TR_AKTUELL/aktuell.json (unverschlüsselt, nicht bei GitHub)
  GitHub Actions: online/inhalt/tr_archiv.bin + online/inhalt/tr.bin (mit SEITEN_CODE entschlüsselt)
Gleiche Rennen-ID: der aktuelle Stand gewinnt (wie app.js archivMischen). tjk.org wird nie abgerufen.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from de_aktuell import entschluesseln  # noqa: E402
from modell import personen_vereinheitlichen  # noqa: E402
from tr_aktuell import pferd_id  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ROH = ROOT / "daten" / "TR_AKTUELL" / "archiv_roh.json"
AKT = ROOT / "daten" / "TR_AKTUELL" / "aktuell.json"
ARCH_BIN = ROOT / "online" / "inhalt" / "tr_archiv.bin"
TR_BIN = ROOT / "online" / "inhalt" / "tr.bin"
DE_JSON = ROOT / "daten" / "DE" / "aktuell.json"
DE_BIN = ROOT / "online" / "inhalt" / "de.bin"
HK_JSON = ROOT / "daten" / "HK" / "aktuell.json"
HK_BIN = ROOT / "online" / "inhalt" / "hk.bin"


def _bin(pfad: Path, code: str) -> dict | None:
    if code and pfad.exists():
        return json.loads(entschluesseln(pfad.read_bytes(), code))
    return None


def auspacken(a: dict) -> list[dict]:
    """Archiv-Format 2 (Pferde als Listen) -> Objekte wie in tr.bin (wie app.js archivAuspacken)."""
    if a.get("archiv") != 2:
        return a.get("rennen", [])
    f = a["pf"]
    out = []
    for r in a["rennen"]:
        r = dict(r)
        ps = []
        for z in r["p"]:
            p = {f[i]: v for i, v in enumerate(z) if v is not None}
            p["id"] = pferd_id(p.get("n", ""))
            ps.append(p)
        r["p"] = ps
        out.append(r)
    return out


def lade_tr(code: str | None = None, bevorzuge_bin: bool = False) -> tuple[list[dict], dict]:
    """(rennen, info). rennen nach Datum, Bahn, Uhrzeit sortiert (wie app.js), Personen vereinheitlicht."""
    code = code if code is not None else os.environ.get("SEITEN_CODE", "")
    info = {}
    arch = None
    if ROH.exists() and not bevorzuge_bin:
        roh = json.loads(ROH.read_text(encoding="utf-8"))
        arch = list(roh["rennen"].values())
        for r in arch:
            for p in r["p"]:
                p.setdefault("id", pferd_id(p.get("n", "")))
        info["archiv"] = str(ROH.name)
    else:
        a = _bin(ARCH_BIN, code)
        arch = auspacken(a) if a else []
        info["archiv"] = ARCH_BIN.name if a else None
    akt = None
    if bevorzuge_bin or not AKT.exists():
        akt = _bin(TR_BIN, code)
        info["aktuell"] = TR_BIN.name if akt else None
    if akt is None and AKT.exists():
        akt = json.loads(AKT.read_text(encoding="utf-8"))
        info["aktuell"] = AKT.name
    akt_r = (akt or {}).get("rennen", [])
    info["stand"] = (akt or {}).get("stand")
    ids = {r["id"] for r in akt_r}
    rennen = [r for r in arch if r["id"] not in ids] + list(akt_r)
    for r in rennen:
        r.setdefault("land", "tr")
    rennen.sort(key=lambda r: r["d"] + r["b"] + (r.get("z") or ""))
    personen_vereinheitlichen(rennen)
    return rennen, info


def lade_de(code: str | None = None, bevorzuge_bin: bool = False) -> dict:
    code = code if code is not None else os.environ.get("SEITEN_CODE", "")
    if (bevorzuge_bin or not DE_JSON.exists()) and code and DE_BIN.exists():
        return json.loads(entschluesseln(DE_BIN.read_bytes(), code))
    if DE_JSON.exists():
        return json.loads(DE_JSON.read_text(encoding="utf-8"))
    return {"rennen": []}


def lade_hk(code: str | None = None, bevorzuge_bin: bool = False) -> dict:
    """Hongkong (racing.hkjc.com, scripts/hk_aktuell.py) – gleiches Format wie de.bin."""
    code = code if code is not None else os.environ.get("SEITEN_CODE", "")
    if (bevorzuge_bin or not HK_JSON.exists()) and code and HK_BIN.exists():
        return json.loads(entschluesseln(HK_BIN.read_bytes(), code))
    if HK_JSON.exists():
        return json.loads(HK_JSON.read_text(encoding="utf-8"))
    return {"rennen": []}
