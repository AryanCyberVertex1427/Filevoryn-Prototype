"""Filevoryn - File integrity verification engine."""

import sqlite3
from pathlib import Path
from typing import NamedTuple
from core.hasher import calculate_sha256
from core.database import (
    save_baseline,
    get_baseline,
    BaselineAuthenticationError,
    KeyUnavailableError,
)

class FileResult(NamedTuple):
    """Store file verification results and SHA-256 fingerprints."""

    status: str
    original_hash: str | None = None
    current_hash: str | None = None


def register_file_detailed(file_path: str | Path) -> FileResult:
    """Register a file and return its SHA-256 fingerprint."""

    path = Path(file_path)

    try:
        if not path.is_file():
            return FileResult("FILE_NOT_FOUND")

        file_hash = calculate_sha256(path)
        save_baseline(path, file_hash)

        return FileResult(
            status="REGISTERED",
            original_hash=file_hash,
            current_hash=file_hash,
        )

    except KeyUnavailableError:
        return FileResult("KEY_UNAVAILABLE")

    except BaselineAuthenticationError:
        return FileResult("BASELINE_AUTHENTICATION_FAILED")

    except sqlite3.IntegrityError:
        return FileResult("ALREADY_REGISTERED")

    except FileNotFoundError:
        return FileResult("FILE_NOT_FOUND")

    except PermissionError:
        return FileResult("ACCESS_DENIED")

    except OSError:
        return FileResult("FILE_ERROR")

    except sqlite3.Error:
        return FileResult("DATABASE_ERROR")


def register_file(file_path: str | Path) -> str:
    """Register a file and return its status."""

    return register_file_detailed(file_path).status


def verify_file_detailed(file_path: str | Path) -> FileResult:
    """Compare fingerprints and return detailed verification results."""

    path = Path(file_path)

    try:
        original_hash = get_baseline(path)

        if original_hash is None:
            return FileResult("NOT_REGISTERED")

        if not path.is_file():
            return FileResult(
                "FILE_NOT_FOUND",
                original_hash=original_hash,
            )

        current_hash = calculate_sha256(path)

        status = (
            "UNCHANGED"
            if current_hash == original_hash
            else "MODIFIED"
        )

        return FileResult(
            status=status,
            original_hash=original_hash,
            current_hash=current_hash,
        )

    except KeyUnavailableError:
        return FileResult("KEY_UNAVAILABLE")

    except BaselineAuthenticationError:
        return FileResult("BASELINE_AUTHENTICATION_FAILED")

    except FileNotFoundError:
        return FileResult("FILE_NOT_FOUND")

    except PermissionError:
        return FileResult("ACCESS_DENIED")

    except OSError:
        return FileResult("FILE_ERROR")

    except sqlite3.Error:
        return FileResult("DATABASE_ERROR")


def verify_file(file_path: str | Path) -> str:
    """Verify a file and return its status."""

    return verify_file_detailed(file_path).status