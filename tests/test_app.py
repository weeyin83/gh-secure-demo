"""Tests for the gh-secure demo HTTP service."""

from __future__ import annotations

import json
import os
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import create_server


class TestNotesService(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["QUIET_LOGS"] = "1"
        self.server = create_server(host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, str] | None = None,
    ) -> tuple[int, dict]:
        url = f"http://127.0.0.1:{self.port}{path}"
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            with err:
                return err.code, json.loads(err.read().decode("utf-8"))

    def test_health_endpoint(self) -> None:
        status, body = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_create_and_list_notes(self) -> None:
        status, created = self._request(
            "POST",
            "/notes",
            {"title": "Baseline", "body": "Initial security check"},
        )
        self.assertEqual(status, 201)
        self.assertEqual(created["note"]["title"], "Baseline")

        status, listing = self._request("GET", "/notes")
        self.assertEqual(status, 200)
        self.assertEqual(len(listing["notes"]), 1)

    def test_rejects_empty_fields(self) -> None:
        status, body = self._request("POST", "/notes", {"title": "", "body": "missing"})
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_rejects_non_string_fields(self) -> None:
        status, body = self._request("POST", "/notes", {"title": None, "body": 123})  # type: ignore[dict-item]
        self.assertEqual(status, 400)
        self.assertEqual(body, {"error": "title and body must be strings"})

    def test_rejects_invalid_content_length(self) -> None:
        url = f"http://127.0.0.1:{self.port}/notes"
        req = Request(url, data=b"{}", headers={"Content-Length": "abc"}, method="POST")
        with self.assertRaises(HTTPError) as ctx:
            urlopen(req, timeout=5)
        with ctx.exception as err:
            self.assertEqual(err.code, 400)
            self.assertEqual(
                json.loads(err.read().decode("utf-8")),
                {"error": "invalid content-length"},
            )


if __name__ == "__main__":
    unittest.main()
