"""Schreibt online/inhalt/stand.json: je Datei ein Fingerabdruck (SHA-256, gekürzt).

Die Seite lädt nur diese kleine Datei immer frisch. Eine Datei, deren Fingerabdruck gleich geblieben ist, nimmt der
Browser aus seinem Speicher. Läuft direkt vor dem Veröffentlichen (GitHub Actions), wird nicht ins Repository geschrieben.
"""
import hashlib
import json
from pathlib import Path

INHALT = Path(__file__).resolve().parent.parent / "online" / "inhalt"


def main() -> None:
    stand = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:16] for f in sorted(INHALT.glob("*.bin"))}
    (INHALT / "stand.json").write_text(json.dumps(stand, separators=(",", ":")), encoding="utf-8")
    print(f"stand.json: {len(stand)} Dateien")


if __name__ == "__main__":
    main()
