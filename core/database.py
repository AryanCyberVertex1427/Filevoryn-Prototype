"""Filevoryn - Local baseline database."""

import sqlite3
import re
import pywintypes
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from core import key_manager
from core.security import generate_signature, verify_signature

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "filevoryn.db"
class BaselineAuthenticationError(Exception):
    """Raised when a stored baseline fails authentication."""


class KeyUnavailableError(Exception):
    """Raised when the authentication key cannot be loaded."""
def _load_authentication_key() -> bytes:
    """Load the existing authentication key safely."""

    try:
        return key_manager.load_key()

    except (OSError, ValueError, pywintypes.error) as exc:
        raise KeyUnavailableError(
            "Authentication key is missing or inaccessible."
        ) from exc


def initialize_database():
    """Create or upgrade the baseline table."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS baselines (
                    id INTEGER PRIMARY KEY,
                    file_path TEXT NOT NULL UNIQUE,
                    file_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    signature TEXT NOT NULL
                        CHECK(length(signature) = 64)
                )
            """)

            columns = {
                row[1]
                for row in conn.execute(
                    "PRAGMA table_info(baselines)"
                )
            }

            if "signature" not in columns:
                count = conn.execute(
                    "SELECT COUNT(*) FROM baselines"
                ).fetchone()[0]

                if count != 0:
                    raise RuntimeError(
                        "Existing unsigned baselines require review."
                    )

                conn.execute("""
                    ALTER TABLE baselines
                    ADD COLUMN signature TEXT NOT NULL
                    CHECK(length(signature) = 64)
                """)


def save_baseline(file_path: str | Path, file_hash: str):
    """Store an authenticated file fingerprint."""

    if not re.fullmatch(r"[0-9a-f]{64}", file_hash):
        raise ValueError("Invalid SHA-256 fingerprint.")

    path = str(Path(file_path).resolve())
    timestamp = datetime.now(timezone.utc).isoformat()

    key = _load_authentication_key()

    signature = generate_signature(
        path,
        file_hash,
        timestamp,
        key
    )

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO baselines
                (file_path, file_hash, created_at, signature)
                VALUES (?, ?, ?, ?)
                """,
                (path, file_hash, timestamp, signature),
            )


def get_baseline(file_path: str | Path) -> str | None:
    """Retrieve and authenticate a stored fingerprint."""

    path = str(Path(file_path).resolve())

    with closing(sqlite3.connect(DB_PATH)) as conn:
        result = conn.execute(
            """
            SELECT file_hash, created_at, signature
            FROM baselines
            WHERE file_path = ?
            """,
            (path,),
        ).fetchone()

    if result is None:
        return None

    file_hash, timestamp, signature = result

    if (
        not isinstance(file_hash, str)
        or not re.fullmatch(r"[0-9a-f]{64}", file_hash)
        or not isinstance(timestamp, str)
        or not isinstance(signature, str)
    ):
        raise BaselineAuthenticationError(
            "Invalid baseline record."
        )

    key = _load_authentication_key()

    if not verify_signature(
        path,
        file_hash,
        timestamp,
        signature,
        key
    ):
        raise BaselineAuthenticationError(
            "Baseline authentication failed."
        )

    return file_hash