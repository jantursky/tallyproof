---
title: Review service and HTTP API
description: Run tallyproof serve to upload documents, confirm or correct extracted values, read the audit log and export the result.
sidebar:
  order: 6
---

`tallyproof serve` runs a local HTTP API where people review documents. There is **no authentication**. Keep it on the loopback address, or put it behind something that authenticates.

## Start it

```sh
uv sync --extra server
uv run tallyproof serve
```

It listens on `127.0.0.1:8000` and stores everything in `tallyproof.db` in the current directory.

| Option | Default | Meaning |
| --- | --- | --- |
| `--db` | `tallyproof.db` | SQLite file. |
| `--web` | none | Folder with a built review UI, served at `/`. |
| `--host` | `127.0.0.1` | Address to listen on. Another address prints a warning. |
| `--port` | `8000` | Port. |
| `--allow-host` | none | Extra `Host` header to accept. Can be repeated. |

Requests are only accepted with a `Host` header of `127.0.0.1`, `localhost` or one added with `--allow-host`. Every request that changes data must carry an `X-Tallyproof` header with any value, which a web page on another origin cannot send.

## Review page

The page shows the PDF on the left. On the right is a queue of the values that
do not pass, fails first. A value that fails only because it shares a sum with a
wrong one is counted under that one. "Show all" lists every field, and the audit
log and the checks of the whole document are at the bottom of the panel. Build
it once, then point `serve` at the result:

```sh
(cd web && npm ci && npm run build)
uv run tallyproof serve --web web/dist
```

Or run the API and the page together in Docker, published to your machine only:

```sh
docker build -t tallyproof .
docker run --rm -p 127.0.0.1:8000:8000 -v tallyproof:/data tallyproof
```

## Endpoints

| Method and path | Purpose |
| --- | --- |
| `GET /api/documents` | List documents with their status, newest first. |
| `POST /api/documents` | Upload a PDF and an extraction. Needs the header. |
| `GET /api/documents/{id}` | The document with fields, page sizes and check results. |
| `GET /api/documents/{id}/pdf` | The uploaded PDF. |
| `POST /api/documents/{id}/fields/{name}` | Confirm or correct one field. Needs the header. |
| `GET /api/documents/{id}/log` | The audit log and whether it is intact. |
| `GET /api/documents/{id}/export` | The extraction with all corrections applied. |

## A session with curl

Run these from the repository root while the server is up, with a new database.

```sh
curl -H "X-Tallyproof: 1" \
  -F "pdf=@examples/sk_micro.pdf" \
  -F "extraction=@examples/sk_micro.json" \
  http://127.0.0.1:8000/api/documents

curl http://127.0.0.1:8000/api/documents

curl -H "X-Tallyproof: 1" -H "Content-Type: application/json" \
  -d '{"action": "confirm", "reviewer": "Reviewer One", "seen": "99999999"}' \
  http://127.0.0.1:8000/api/documents/1/fields/ico

curl http://127.0.0.1:8000/api/documents/1/log
curl http://127.0.0.1:8000/api/documents/1/export
```

A review request has these keys:

| Key | Meaning |
| --- | --- |
| `action` | `confirm` or `correct`. |
| `reviewer` | Name of the person, 1 to 100 characters. |
| `seen` | The value the reviewer was looking at. |
| `value` | The new value. Required for `correct`. |

## How review works

- Uploads are never changed. Actions are appended to a log.
- A confirmation does not change the check status. A field stays `unknown` or `fail` if the checks say so.
- A correction replaces the value and drops the printed `text`, which belonged to the old value. The checks run again.
- `seen` stops two reviewers from overwriting each other.
- Each log entry carries the hash of the one before it, so an edit or removal in the middle of the log is detected. Removing the newest entries is not detected, and the log is not signed: someone who can write the database file can rebuild the whole chain.

## Limits and errors

A PDF may be up to 20 MB and 500 pages, an extraction up to 2 MB with at most 2,000 fields, 300 relations, 5,000 terms and 12 columns.

| Code | Meaning |
| --- | --- |
| `400` | Bad upload, unknown country, or a wrong `Host` header. |
| `403` | The `X-Tallyproof` header is missing. |
| `404` | No such document or field. |
| `409` | `seen` no longer matches. Reload the document. |
| `411` | A change without a `Content-Length`. |
| `413` | A file is too large. |
| `422` | Invalid request, a correction without a value, or an unchanged value. |
