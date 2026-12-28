"""Filevoryn - Local baseline database."""

import sqlite3
import re
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "filevoryn.db"


def initialize_database():
    """Create the local database and baseline table."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS baselines (
                    id INTEGER PRIMARY KEY,
                    file_path TEXT NOT NULL UNIQUE,
                    file_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)


def save_baseline(file_path: str | Path, file_hash: str):
    """Store a new fingerprint without overwriting an existing one."""

    if not re.fullmatch(r"[0-9a-f]{64}", file_hash):
        raise ValueError("Invalid SHA-256 fingerprint.")

    path = str(Path(file_path).resolve())
    timestamp = datetime.now(timezone.utc).isoformat()

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO baselines
                (file_path, file_hash, created_at)
                VALUES (?, ?, ?)
                """,
                (path, file_hash, timestamp),
            )


def get_baseline(file_path: str | Path) -> str | None:
    """Retrieve the stored fingerprint of a file."""

    path = str(Path(file_path).resolve())

    with closing(sqlite3.connect(DB_PATH)) as conn:
        result = conn.execute(
            "SELECT file_hash FROM baselines WHERE file_path = ?",
            (path,),
        ).fetchone()

    return result[0] if result else None