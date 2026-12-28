"""Automated key management tests for Filevoryn."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core import key_manager
from core.security import generate_secret_key


class TestKeyManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.folder = Path(self.temp_dir.name)
        self.key_path = self.folder / "test.key"

        self.patcher = patch.multiple(
            key_manager,
            KEY_DIR=self.folder,
            KEY_PATH=self.key_path
        )

        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_key_protection(self):
        key = generate_secret_key()
        protected = key_manager.protect_key(key)

        self.assertIsInstance(protected, bytes)
        self.assertNotEqual(protected, key)

    def test_key_recovery(self):
        key = generate_secret_key()
        protected = key_manager.protect_key(key)
        recovered = key_manager.unprotect_key(protected)

        self.assertEqual(key, recovered)

    def test_key_creation(self):
        key = key_manager.create_key()

        self.assertTrue(self.key_path.is_file())
        self.assertEqual(len(key), 32)

    def test_key_loading(self):
        original = key_manager.create_key()
        loaded = key_manager.load_key()

        self.assertEqual(original, loaded)

    def test_plaintext_not_stored(self):
        key = key_manager.create_key()
        stored_data = self.key_path.read_bytes()

        self.assertNotIn(key, stored_data)

    def test_overwrite_prevention(self):
        original = key_manager.create_key()

        with self.assertRaises(FileExistsError):
            key_manager.create_key()

        self.assertEqual(key_manager.load_key(), original)

    def test_missing_key(self):
        with self.assertRaises(FileNotFoundError):
            key_manager.load_key()

    def test_invalid_key_length(self):
        with self.assertRaises(ValueError):
            key_manager.protect_key(b"short")

    def test_empty_protected_key(self):
        with self.assertRaises(ValueError):
            key_manager.unprotect_key(b"")


if __name__ == "__main__":
    unittest.main()