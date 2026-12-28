"""Filevoryn - File integrity verification engine."""

import sqlite3
from pathlib import Path

from core.hasher import calculate_sha256
from core.database import (
    save_baseline,
    get_baseline,
    BaselineAuthenticationError,
    KeyUnavailableError,
)


def register_file(file_path: str | Path) -> str:
    """Register a file and store its original fingerprint."""

    path = Path(file_path)

    try:
        if not path.is_file():
            return "FILE_NOT_FOUND"

        file_hash = calculate_sha256(path)
        save_baseline(path, file_hash)

        return "REGISTERED"
    except KeyUnavailableError:
        return "KEY_UNAVAILABLE"

    except BaselineAuthenticationError:
        return "BASELINE_AUTHENTICATION_FAILED"

    except sqlite3.IntegrityError:
        return "ALREADY_REGISTERED"

    except FileNotFoundError:
        return "FILE_NOT_FOUND"

    except PermissionError:
        return "ACCESS_DENIED"

    except OSError:
        return "FILE_ERROR"

    except sqlite3.Error:
        return "DATABASE_ERROR"


def verify_file(file_path: str | Path) -> str:
    """Compare the current fingerprint with the baseline."""

    path = Path(file_path)

    try:
        original_hash = get_baseline(path)

        if original_hash is None:
            return "NOT_REGISTERED"

        if not path.is_file():
            return "FILE_NOT_FOUND"

        current_hash = calculate_sha256(path)

        if current_hash == original_hash:
            return "UNCHANGED"

        return "MODIFIED"
    except KeyUnavailableError:
        return "KEY_UNAVAILABLE"

    except BaselineAuthenticationError:
        return "BASELINE_AUTHENTICATION_FAILED"

    except FileNotFoundError:
        return "FILE_NOT_FOUND"

    except PermissionError:
        return "ACCESS_DENIED"

    except OSError:
        return "FILE_ERROR"

    except sqlite3.Error:
        return "DATABASE_ERROR"