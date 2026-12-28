"""Automated tests for Filevoryn's hashing module."""

import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from core.hasher import calculate_sha256


class TestHasher(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.file = Path(self.temp_dir.name) / "sample.txt"

    def test_correct_hash(self):
        self.file.write_bytes(b"abc")
        expected = (
            "ba7816bf8f01cfea414140de5dae2223"
            "b00361a396177a9cb410ff61f20015ad"
        )
        self.assertEqual(calculate_sha256(self.file), expected)

    def test_unchanged_file(self):
        self.file.write_bytes(b"Filevoryn")
        first = calculate_sha256(self.file)
        second = calculate_sha256(self.file)
        self.assertEqual(first, second)

    def test_modified_file(self):
        self.file.write_bytes(b"Filevoryn")
        original = calculate_sha256(self.file)

        self.file.write_bytes(b"Filevoryn!")
        modified = calculate_sha256(self.file)

        self.assertNotEqual(original, modified)

    def test_empty_file(self):
        self.file.write_bytes(b"")
        expected = hashlib.sha256(b"").hexdigest()
        self.assertEqual(calculate_sha256(self.file), expected)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            calculate_sha256(self.file)

    def test_large_file(self):
        content = b"A" * (3 * 1024 * 1024 + 1)
        self.file.write_bytes(content)
        expected = hashlib.sha256(content).hexdigest()
        self.assertEqual(calculate_sha256(self.file), expected)


if __name__ == "__main__":
    unittest.main()