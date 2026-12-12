# gh-secure-demo

A small Python HTTP service built as a clean demonstration repository for GitHub Security Lab's [`gh-secure`](https://github.com/GitHubSecurityLab/gh-secure) CLI extension.

## What it does

`app.py` exposes three endpoints using Python's standard library:

- `GET /health` returns `{"status": "ok"}`.
- `GET /notes` returns all in-memory notes.
- `POST /notes` validates and stores a JSON note with `title` and `body`.

## Running locally

Requires Python 3.11 or newer.

```bash
python app.py
```

The server listens on `http://127.0.0.1:8000` by default (configurable with `HOST` and `PORT`).

## Running tests

```bash
python -m unittest discover -s tests -v
```
