"""Automated verification engine tests for Filevoryn."""
import hashlib
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core import database
from core import verifier
from core import key_manager

class TestVerifier(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.folder = Path(self.temp_dir.name)
        self.file = self.folder / "sample.txt"
        self.file.write_bytes(b"Original Filevoryn data")

        self.patcher = patch.multiple(
            database,
            DATA_DIR=self.folder,
            DB_PATH=self.folder / "test.db"
        )

        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.key_patcher = patch.multiple(
            key_manager,
            KEY_DIR=self.folder,
            KEY_PATH=self.folder / "test.key"
        )

        self.key_patcher.start()
        self.addCleanup(self.key_patcher.stop)

        key_manager.create_key()

        database.initialize_database()

    def test_registration(self):
        result = verifier.register_file(self.file)
        self.assertEqual(result, "REGISTERED")

    def test_duplicate_registration(self):
        verifier.register_file(self.file)
        result = verifier.register_file(self.file)
        self.assertEqual(result, "ALREADY_REGISTERED")

    def test_unchanged_file(self):
        verifier.register_file(self.file)
        result = verifier.verify_file(self.file)
        self.assertEqual(result, "UNCHANGED")

    def test_modified_file(self):
        verifier.register_file(self.file)

        self.file.write_bytes(b"Modified Filevoryn data")

        result = verifier.verify_file(self.file)
        self.assertEqual(result, "MODIFIED")

    def test_deleted_file(self):
        verifier.register_file(self.file)

        self.file.unlink()

        result = verifier.verify_file(self.file)
        self.assertEqual(result, "FILE_NOT_FOUND")

    def test_unregistered_file(self):
        result = verifier.verify_file(self.file)
        self.assertEqual(result, "NOT_REGISTERED")

    def test_permission_denied(self):
        verifier.register_file(self.file)

        with patch.object(
            verifier,
            "calculate_sha256",
            side_effect=PermissionError
        ):
            result = verifier.verify_file(self.file)

        self.assertEqual(result, "ACCESS_DENIED")

    def test_database_error(self):
        with patch.object(
            verifier,
            "get_baseline",
            side_effect=sqlite3.OperationalError
        ):
            result = verifier.verify_file(self.file)

        self.assertEqual(result, "DATABASE_ERROR")

    def test_file_error(self):
        verifier.register_file(self.file)

        with patch.object(
            verifier,
            "calculate_sha256",
            side_effect=OSError
        ):
            result = verifier.verify_file(self.file)

        self.assertEqual(result, "FILE_ERROR")

    def test_baseline_preservation(self):
        verifier.register_file(self.file)

        original_hash = database.get_baseline(self.file)

        self.file.write_bytes(b"Unexpected modification")

        self.assertEqual(
            verifier.verify_file(self.file),
            "MODIFIED"
        )

        self.assertEqual(
            database.get_baseline(self.file),
            original_hash
        )

    def test_registration_missing_key(self):
        with patch.object(
            key_manager, "load_key",
            side_effect=FileNotFoundError
        ):
            result = verifier.register_file(self.file)

        self.assertEqual(result, "KEY_UNAVAILABLE")
        self.assertIsNone(database.get_baseline(self.file))

    def test_verification_missing_key(self):
        verifier.register_file(self.file)

        with patch.object(
            key_manager, "load_key",
            side_effect=FileNotFoundError
        ):
            result = verifier.verify_file(self.file)

        self.assertEqual(result, "KEY_UNAVAILABLE")

    def test_verification_inaccessible_key(self):
        verifier.register_file(self.file)

        with patch.object(
            key_manager, "load_key",
            side_effect=PermissionError
        ):
            result = verifier.verify_file(self.file)

        self.assertEqual(result, "KEY_UNAVAILABLE")

    def test_verification_tampered_baseline(self):
        verifier.register_file(self.file)

        conn = sqlite3.connect(database.DB_PATH)
        try:
            with conn:
                conn.execute(
                    "UPDATE baselines SET signature = ?",
                    ("0" * 64,)
                )
        finally:
            conn.close()

        result = verifier.verify_file(self.file)

        self.assertEqual(
            result,
            "BASELINE_AUTHENTICATION_FAILED"
        )
    def test_detailed_registration(self):
        expected = hashlib.sha256(
            self.file.read_bytes()
        ).hexdigest()

        result = verifier.register_file_detailed(self.file)

        self.assertEqual(result.status, "REGISTERED")
        self.assertEqual(result.original_hash, expected)
        self.assertEqual(result.current_hash, expected)

    def test_detailed_unchanged_file(self):
        verifier.register_file(self.file)

        expected = hashlib.sha256(
            self.file.read_bytes()
        ).hexdigest()

        result = verifier.verify_file_detailed(self.file)

        self.assertEqual(result.status, "UNCHANGED")
        self.assertEqual(result.original_hash, expected)
        self.assertEqual(result.current_hash, expected)

    def test_detailed_modified_file(self):
        original = hashlib.sha256(
            self.file.read_bytes()
        ).hexdigest()

        verifier.register_file(self.file)

        self.file.write_bytes(b"Modified Filevoryn data")

        current = hashlib.sha256(
            self.file.read_bytes()
        ).hexdigest()

        result = verifier.verify_file_detailed(self.file)

        self.assertEqual(result.status, "MODIFIED")
        self.assertEqual(result.original_hash, original)
        self.assertEqual(result.current_hash, current)
        self.assertNotEqual(
            result.original_hash,
            result.current_hash,
        )

    def test_detailed_missing_file(self):
        original = hashlib.sha256(
            self.file.read_bytes()
        ).hexdigest()

        verifier.register_file(self.file)
        self.file.unlink()

        result = verifier.verify_file_detailed(self.file)

        self.assertEqual(result.status, "FILE_NOT_FOUND")
        self.assertEqual(result.original_hash, original)
        self.assertIsNone(result.current_hash)

    def test_detailed_unregistered_file(self):
        result = verifier.verify_file_detailed(self.file)

        self.assertEqual(result.status, "NOT_REGISTERED")
        self.assertIsNone(result.original_hash)
        self.assertIsNone(result.current_hash)

    def test_detailed_tampered_baseline(self):
        verifier.register_file(self.file)

        conn = sqlite3.connect(database.DB_PATH)
        try:
            with conn:
                conn.execute(
                    "UPDATE baselines SET signature = ?",
                    ("0" * 64,),
                )
        finally:
            conn.close()

        result = verifier.verify_file_detailed(self.file)

        self.assertEqual(
            result.status,
            "BASELINE_AUTHENTICATION_FAILED",
        )
        self.assertIsNone(result.original_hash)
        self.assertIsNone(result.current_hash)


if __name__ == "__main__":
    unittest.main()