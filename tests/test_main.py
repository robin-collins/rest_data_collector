import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import main


class AppendEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.output_dir = Path(self.temp_dir.name)
        self.client = TestClient(main.app)

    def post_append(self, payload: dict, api_key: str = "secret"):
        with patch.object(main, "API_KEY", "secret"), patch.object(main, "OUTPUT_DIR", self.output_dir):
            return self.client.post("/append", json=payload, headers={"X-API-Key": api_key})

    def test_append_writes_valid_payload(self) -> None:
        response = self.post_append({"filename": "example-1.txt", "writable_data": "hello\n"})

        self.assertEqual(response.status_code, 201)
        self.assertEqual((self.output_dir / "example-1.txt").read_text(encoding="utf-8"), "hello\n")

    def test_rejects_path_traversal_filename(self) -> None:
        response = self.post_append({"filename": "../secret.txt", "writable_data": "hello"})

        self.assertEqual(response.status_code, 422)
        self.assertFalse((self.output_dir.parent / "secret.txt").exists())

    def test_rejects_disallowed_filename_characters(self) -> None:
        response = self.post_append({"filename": "bad name.txt", "writable_data": "hello"})

        self.assertEqual(response.status_code, 422)

    def test_rejects_too_long_filename(self) -> None:
        response = self.post_append({"filename": f"{'a' * 129}.txt", "writable_data": "hello"})

        self.assertEqual(response.status_code, 422)

    def test_rejects_empty_writable_data(self) -> None:
        response = self.post_append({"filename": "example.txt", "writable_data": ""})

        self.assertEqual(response.status_code, 422)

    def test_rejects_too_large_writable_data(self) -> None:
        response = self.post_append({"filename": "example.txt", "writable_data": "x" * 1_000_001})

        self.assertEqual(response.status_code, 422)

    def test_rejects_extra_fields(self) -> None:
        response = self.post_append({"filename": "example.txt", "writable_data": "hello", "extra": "nope"})

        self.assertEqual(response.status_code, 422)

    def test_rejects_invalid_api_key(self) -> None:
        response = self.post_append({"filename": "example.txt", "writable_data": "hello"}, api_key="wrong")

        self.assertEqual(response.status_code, 401)
        self.assertFalse((self.output_dir / "example.txt").exists())


if __name__ == "__main__":
    unittest.main()
