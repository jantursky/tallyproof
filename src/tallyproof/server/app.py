"""HTTP API for reviewing documents on one machine.

There is no authentication. Bind it to the loopback address, or put it behind
something that authenticates. Requests that change data must carry the
``X-Tallyproof`` header, which a web page on another origin cannot send. They
are refused before their body is read.
"""

from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi import Path as PathParam
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.base import RequestResponseEndpoint

from ..document import Document, visible_box
from ..model import Extraction, Status
from ..packs import load_pack
from .review import DocumentView, PageSize, current_extraction, same_value, view
from .store import Event, Store, Stored

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
# The list checks every document again, so one upload must stay cheap to check.
MAX_FIELDS = 2000
MAX_RELATIONS = 300
MAX_TERMS = 5000
MAX_COLUMNS = 12
LOCAL_HOSTS = ("127.0.0.1", "localhost")
SECURITY_HEADERS = {
    "Content-Security-Policy": "frame-ancestors 'none'",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
}
DocumentId = Annotated[int, PathParam(ge=1, le=2**63 - 1)]


class Summary(BaseModel):
    id: int
    name: str
    created_at: str
    country: str
    status: Status


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["confirm", "correct"]
    reviewer: str = Field(min_length=1, max_length=100, pattern=r"\S")
    value: str | None = Field(default=None, max_length=1000)
    seen: str
    """The value the reviewer was looking at, so that two reviewers cannot overwrite."""


class LogEntry(BaseModel):
    at: str
    reviewer: str
    action: str
    field: str | None
    old: str | None
    new: str | None
    hash: str


class Log(BaseModel):
    intact: bool
    entries: list[LogEntry]


def _refusal(request: Request) -> JSONResponse | None:
    """Turn away a change before its body is received."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    if "x-tallyproof" not in request.headers:
        return JSONResponse({"detail": "missing X-Tallyproof header"}, 403)
    length = request.headers.get("content-length", "")
    if not length.isdigit():
        return JSONResponse({"detail": "a Content-Length is required"}, 411)
    if int(length) > MAX_PDF_BYTES + MAX_JSON_BYTES + 64 * 1024:
        return JSONResponse({"detail": "the upload is too large"}, 413)
    return None


def _check_limits(extraction: Extraction) -> None:
    names = [f.name for f in extraction.fields]
    if len(names) != len(set(names)):
        raise ValueError("field names must be unique")
    if any(not n.isprintable() or n in (".", "..") for n in names):
        raise ValueError("a field name must be printable and not '.' or '..'")
    relations = extraction.relations
    columns = {n.rpartition(".")[2] for n in names if "." in n}
    terms = sum(len(r.plus) + len(r.minus) for r in relations)
    if (
        len(names) > MAX_FIELDS
        or len(relations) > MAX_RELATIONS
        or terms > MAX_TERMS
        or len(columns) > MAX_COLUMNS
    ):
        raise ValueError(
            f"at most {MAX_FIELDS} fields, {MAX_RELATIONS} relations, "
            f"{MAX_TERMS} terms and {MAX_COLUMNS} columns"
        )


def _read(upload: UploadFile, limit: int) -> bytes:
    data = upload.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"{upload.filename}: larger than {limit // 1024 // 1024} MB")
    return data


@lru_cache(maxsize=8)
def _parse(pdf: bytes) -> tuple[Document, tuple[PageSize, ...]]:
    import pdfplumber

    with pdfplumber.open(io.BytesIO(pdf)) as source:
        boxes = [visible_box(p) for p in source.pages]
    sizes = tuple(PageSize(width=x1 - x0, height=b - t) for x0, t, x1, b in boxes)
    return Document.from_pdf(io.BytesIO(pdf)), sizes


def create_app(
    database: str | Path,
    web: str | Path | None = None,
    hosts: tuple[str, ...] = LOCAL_HOSTS,
) -> FastAPI:
    store = Store(database)
    app = FastAPI(title="Tallyproof", docs_url=None, redoc_url=None)

    @app.middleware("http")
    async def guard(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = _refusal(request) or await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(hosts))

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, error: RequestValidationError) -> JSONResponse:
        # The default answer echoes the input, which may not be encodable.
        return JSONResponse({"detail": [{"msg": e["msg"]} for e in error.errors()]}, 422)

    def stored(document_id: int) -> Stored:
        found = store.get(document_id)
        if found is None:
            raise HTTPException(404, "no such document")
        return found

    def build(item: Stored, events: list[Event] | None = None) -> DocumentView:
        pdf = store.pdf(item.id)
        assert pdf is not None
        document, pages = _parse(pdf)
        return view(
            item.id,
            item.name,
            item.created_at,
            Extraction.model_validate_json(item.extraction),
            store.events(item.id) if events is None else events,
            document,
            list(pages),
        )

    @app.get("/api/documents")
    def list_documents() -> list[Summary]:
        summaries = []
        for item in store.documents():
            full = build(item)
            summaries.append(
                Summary(
                    id=full.id,
                    name=full.name,
                    created_at=full.created_at,
                    country=full.country,
                    status=full.status,
                )
            )
        return summaries

    @app.post("/api/documents", status_code=201)
    def upload(
        pdf: Annotated[UploadFile, File()], extraction: Annotated[UploadFile, File()]
    ) -> DocumentView:
        data = _read(pdf, MAX_PDF_BYTES)
        raw = _read(extraction, MAX_JSON_BYTES)
        try:
            parsed = Extraction.model_validate_json(raw)
            load_pack(parsed.country)
            _check_limits(parsed)
            _parse(data)
        except Exception as error:
            # A broken PDF raises library specific errors; all of them mean bad input.
            raise HTTPException(400, f"{type(error).__name__}: {error}"[:500]) from None
        name = Path(pdf.filename or "document.pdf").name[:200]
        return build(stored(store.add(name, data, parsed.model_dump_json())))

    @app.get("/api/documents/{document_id}")
    def read(document_id: DocumentId) -> DocumentView:
        return build(stored(document_id))

    @app.get("/api/documents/{document_id}/pdf")
    def download(document_id: DocumentId) -> Response:
        stored(document_id)
        return Response(
            store.pdf(document_id),
            media_type="application/pdf",
            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
        )

    @app.post("/api/documents/{document_id}/fields/{name:path}")
    def review(document_id: DocumentId, name: str, request: ReviewRequest) -> DocumentView:
        item = stored(document_id)
        original = Extraction.model_validate_json(item.extraction)
        proposed = next((f for f in original.fields if f.name == name), None)
        if proposed is None:
            raise HTTPException(404, "no such field")
        reviewer = request.reviewer.strip()
        if not reviewer.isprintable():
            raise HTTPException(422, "the reviewer name has characters that cannot be printed")

        def decide(events: list[Event]) -> tuple[str, str]:
            current = current_extraction(original, events)
            field = next(f for f in current.fields if f.name == name)
            old = str(field.value)
            if request.seen != old:
                raise HTTPException(409, "the value changed, reload the document")
            if request.action == "confirm":
                return old, old
            new = (request.value or "").strip()
            # A value that the model would refuse must never reach the log.
            if not new.strip(" -") or not new.isprintable():
                raise HTTPException(422, "a correction needs a value")
            if same_value(field, new):
                raise HTTPException(422, "the value is unchanged, confirm it instead")
            return old, new

        store.record(document_id, reviewer, request.action, name, decide)
        return build(item)

    @app.get("/api/documents/{document_id}/log")
    def log(document_id: DocumentId) -> Log:
        stored(document_id)
        return Log(
            intact=store.intact(document_id),
            entries=[
                LogEntry(
                    at=e.at,
                    reviewer=e.reviewer,
                    action=e.action,
                    field=e.field,
                    old=e.old,
                    new=e.new,
                    hash=e.hash,
                )
                for e in store.events(document_id)
            ],
        )

    @app.get("/api/documents/{document_id}/export")
    def export(document_id: DocumentId) -> Extraction:
        item = stored(document_id)
        original = Extraction.model_validate_json(item.extraction)
        return current_extraction(original, store.events(document_id))

    if web is not None:
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app
