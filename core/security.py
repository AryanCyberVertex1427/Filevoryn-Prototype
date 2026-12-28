"""Filevoryn - Baseline authentication module."""

import hashlib
import hmac
import json
import secrets


KEY_SIZE = 32


def generate_secret_key() -> bytes:
    """Generate a cryptographically random 256-bit key."""

    return secrets.token_bytes(KEY_SIZE)


def generate_signature(
    file_path: str,
    file_hash: str,
    created_at: str,
    secret_key: bytes
) -> str:
    """Generate an authentication tag for a baseline."""

    if not isinstance(secret_key, bytes) or len(secret_key) != KEY_SIZE:
        raise ValueError("Invalid secret key.")

    payload = json.dumps(
        {
            "version": 1,
            "file_path": file_path,
            "file_hash": file_hash,
            "created_at": created_at
        },
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    return hmac.new(
        secret_key,
        payload,
        hashlib.sha256
    ).hexdigest()


def verify_signature(
    file_path: str,
    file_hash: str,
    created_at: str,
    stored_signature: str,
    secret_key: bytes
) -> bool:
    """Check whether a baseline authentication tag is valid."""

    if not isinstance(stored_signature, str):
        return False

    if len(stored_signature) != 64 or not stored_signature.isascii():
        return False

    expected_signature = generate_signature(
        file_path,
        file_hash,
        created_at,
        secret_key
    )

    return hmac.compare_digest(
        expected_signature,
        stored_signature
    )