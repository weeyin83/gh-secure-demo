"""Small HTTP service for demonstrating GitHub security tooling with gh-secure."""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from typing import Any


class NoteStore:
    """In-memory store for short status notes."""

    def __init__(self) -> None:
        self._notes: list[dict[str, Any]] = []

    def list_notes(self) -> list[dict[str, Any]]:
        return list(self._notes)

    def add_note(self, title: str, body: str) -> dict[str, Any]:
        note = {
            "id": len(self._notes) + 1,
            "title": title,
            "body": body,
        }
        self._notes.append(note)
        return note


def make_handler(store: NoteStore) -> type[BaseHTTPRequestHandler]:
    class RequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(HTTPStatus.OK, {"status": "ok"})
                return
            if self.path == "/notes":
                self._send_json(HTTPStatus.OK, {"notes": store.list_notes()})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path != "/notes":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return

            raw_length = self.headers.get("Content-Length", "0")
            try:
                content_length = int(raw_length)
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid content-length"})
                return

            if content_length <= 0 or content_length > 16_384:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid payload size"})
                return

            raw_body = self.rfile.read(content_length)
            try:
                data = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid json"})
                return

            if not isinstance(data, dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "json object required"})
                return

            raw_title = data.get("title")
            raw_body = data.get("body")
            if not isinstance(raw_title, str) or not isinstance(raw_body, str):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "title and body must be strings"},
                )
                return

            title = raw_title.strip()
            body = raw_body.strip()
            if not title or not body:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "title and body are required"},
                )
                return

            note = store.add_note(title=title, body=body)
            self._send_json(HTTPStatus.CREATED, {"note": note})

        def log_message(self, format: str, *args: Any) -> None:
            # Keep test output clean unless running as a standalone server.
            if os.environ.get("QUIET_LOGS") == "1":
                return
            super().log_message(format, *args)

    return RequestHandler


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    store = NoteStore()
    return ThreadingHTTPServer((host, port), make_handler(store))


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = create_server(host=host, port=port)
    print(f"Listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
