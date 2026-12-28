"""Automated security tests for Filevoryn."""

import unittest

from core.security import (
    generate_secret_key,
    generate_signature,
    verify_signature
)


class TestSecurity(unittest.TestCase):

    def setUp(self):
        self.key = generate_secret_key()
        self.path = "sample.txt"
        self.file_hash = "a" * 64
        self.timestamp = "2026-12-28T12:00:00+00:00"

        self.signature = generate_signature(
            self.path,
            self.file_hash,
            self.timestamp,
            self.key
        )

    def test_key_length(self):
        self.assertEqual(len(self.key), 32)

    def test_unique_keys(self):
        another_key = generate_secret_key()
        self.assertNotEqual(self.key, another_key)

    def test_valid_signature(self):
        result = verify_signature(
            self.path,
            self.file_hash,
            self.timestamp,
            self.signature,
            self.key
        )
        self.assertTrue(result)

    def test_modified_hash(self):
        result = verify_signature(
            self.path,
            "b" * 64,
            self.timestamp,
            self.signature,
            self.key
        )
        self.assertFalse(result)

    def test_modified_path(self):
        result = verify_signature(
            "changed.txt",
            self.file_hash,
            self.timestamp,
            self.signature,
            self.key
        )
        self.assertFalse(result)

    def test_modified_timestamp(self):
        result = verify_signature(
            self.path,
            self.file_hash,
            "2025-01-01T00:00:00+00:00",
            self.signature,
            self.key
        )
        self.assertFalse(result)

    def test_wrong_key(self):
        result = verify_signature(
            self.path,
            self.file_hash,
            self.timestamp,
            self.signature,
            generate_secret_key()
        )
        self.assertFalse(result)

    def test_invalid_signature(self):
        result = verify_signature(
            self.path,
            self.file_hash,
            self.timestamp,
            "invalid",
            self.key
        )
        self.assertFalse(result)

    def test_invalid_key_length(self):
        with self.assertRaises(ValueError):
            generate_signature(
                self.path,
                self.file_hash,
                self.timestamp,
                b"short"
            )


if __name__ == "__main__":
    unittest.main()