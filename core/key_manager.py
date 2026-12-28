"""Filevoryn - Windows DPAPI key management."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import win32crypt

from core.security import generate_secret_key, KEY_SIZE


KEY_DIR = Path(os.environ["LOCALAPPDATA"]) / "Filevoryn"
KEY_PATH = KEY_DIR / "authentication.key"

UI_FORBIDDEN = 0x01


def protect_key(key: bytes) -> bytes:
    """Protect a secret key using Windows DPAPI."""

    if not isinstance(key, bytes) or len(key) != KEY_SIZE:
        raise ValueError("Invalid secret key.")

    return win32crypt.CryptProtectData(
        key,
        "Filevoryn Authentication Key",
        None,
        None,
        None,
        UI_FORBIDDEN
    )


def unprotect_key(protected_key: bytes) -> bytes:
    """Retrieve a DPAPI-protected secret key."""

    if not protected_key:
        raise ValueError("Empty protected key.")

    _, key = win32crypt.CryptUnprotectData(
        protected_key,
        None,
        None,
        None,
        UI_FORBIDDEN
    )

    if len(key) != KEY_SIZE:
        raise ValueError("Invalid recovered key.")

    return key


def create_key() -> bytes:
    """Create a protected key without replacing an existing key."""

    KEY_DIR.mkdir(parents=True, exist_ok=True)

    if KEY_PATH.exists():
        raise FileExistsError("Authentication key already exists.")

    key = generate_secret_key()
    protected_key = protect_key(key)

    temp_path = None

    try:
        with NamedTemporaryFile(
            dir=KEY_DIR,
            delete=False
        ) as temp_file:

            temp_path = Path(temp_file.name)
            temp_file.write(protected_key)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        # Windows refuses to rename over an existing file.
        temp_path.rename(KEY_PATH)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    return key


def load_key() -> bytes:
    """Load the existing protected authentication key."""

    protected_key = KEY_PATH.read_bytes()

    return unprotect_key(protected_key)