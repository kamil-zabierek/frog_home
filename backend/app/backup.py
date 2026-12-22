"""Spójna kopia bazy SQLite na standardowe wyjście (`make backup`).

Używa API kopii zapasowej SQLite, więc kopia jest poprawna także wtedy, gdy aplikacja akurat zapisuje.
    python -m app.backup > kopia.db
"""

import sqlite3
import sys
import tempfile
from pathlib import Path

from .config import settings


def backup_bytes(database_path: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "backup.db"
        source = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
        target = sqlite3.connect(copy)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        return copy.read_bytes()


def main() -> None:
    url = settings.database_url
    if not url.startswith("sqlite:///"):
        sys.exit("Kopia działa tylko dla bazy SQLite")
    sys.stdout.buffer.write(backup_bytes(url.removeprefix("sqlite:///")))


if __name__ == "__main__":
    main()
