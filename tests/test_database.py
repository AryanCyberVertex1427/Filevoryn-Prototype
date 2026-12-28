"""Automated database tests for Filevoryn."""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import closing

from core import database
from core import key_manager

class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.folder = Path(self.temp_dir.name)
        self.db_path = self.folder / "test.db"
        self.file = self.folder / "sample.txt"
        self.valid_hash = "a" * 64

        self.patcher = patch.multiple(
            database,
            DATA_DIR=self.folder,
            DB_PATH=self.db_path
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

    def test_database_creation(self):
        self.assertTrue(self.db_path.is_file())

        with closing(sqlite3.connect(self.db_path)) as conn:
            result = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='baselines'"
            ).fetchone()

        self.assertIsNotNone(result)

    def test_save_baseline(self):
        database.save_baseline(self.file, self.valid_hash)

        with closing(sqlite3.connect(self.db_path)) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM baselines"
            ).fetchone()[0]

        self.assertEqual(count, 1)

    def test_retrieve_baseline(self):
        database.save_baseline(self.file, self.valid_hash)

        result = database.get_baseline(self.file)

        self.assertEqual(result, self.valid_hash)

    def test_duplicate_baseline(self):
        database.save_baseline(self.file, self.valid_hash)

        with self.assertRaises(sqlite3.IntegrityError):
            database.save_baseline(self.file, "b" * 64)

        self.assertEqual(
            database.get_baseline(self.file),
            self.valid_hash
        )

    def test_invalid_hash(self):
        with self.assertRaises(ValueError):
            database.save_baseline(self.file, "invalid_hash")

    def test_unknown_file(self):
        result = database.get_baseline(self.file)
        self.assertIsNone(result)

    def test_tampered_hash(self):
        database.save_baseline(self.file, self.valid_hash)

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    "UPDATE baselines SET file_hash = ?",
                    ("f" * 64,),
                )

        with self.assertRaises(
            database.BaselineAuthenticationError
        ):
            database.get_baseline(self.file)

    def test_tampered_timestamp(self):
        database.save_baseline(self.file, self.valid_hash)

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    "UPDATE baselines SET created_at = ?",
                    ("2000-01-01T00:00:00+00:00",),
                )

        with self.assertRaises(
            database.BaselineAuthenticationError
        ):
            database.get_baseline(self.file)

    def test_tampered_signature(self):
        database.save_baseline(self.file, self.valid_hash)

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    "UPDATE baselines SET signature = ?",
                    ("0" * 64,),
                )

        with self.assertRaises(
            database.BaselineAuthenticationError
        ):
            database.get_baseline(self.file)

if __name__ == "__main__":
    unittest.main()