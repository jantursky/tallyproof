"""``tallyproof check extraction.json [--pdf statement.pdf]``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from .document import Document
from .engine import verify
from .model import Extraction, Report, Status

EXIT_CODES = {Status.PASS: 0, Status.FAIL: 1, Status.UNKNOWN: 2}
EXIT_ERROR = 3


def _text(report: Report) -> str:
    lines = [f"Document: {report.status.upper()}"]
    for result in report.results:
        if result.status is Status.PASS:
            continue
        where = "".join(f" [p{e.page}: {e.text!r}]" for e in result.evidence[:2])
        names = f" {', '.join(result.fields[:3])}" if result.fields else ""
        lines.append(
            f"  {result.status.upper():7} {result.check}/{result.reason}{names}: "
            f"{result.message}{where}"
        )
    passed = sum(r.status is Status.PASS for r in report.results)
    lines.append(f"{passed} of {len(report.results)} checks passed")
    return "\n".join(lines)


def _serve(args: argparse.Namespace) -> int:
    try:
        import uvicorn

        from .server.app import LOCAL_HOSTS, create_app
    except ImportError:
        print(
            'tallyproof: serve needs the extra: pip install "tallyproof[server]"', file=sys.stderr
        )
        return EXIT_ERROR
    if args.host not in LOCAL_HOSTS:
        print("tallyproof: warning: no authentication, do not expose this port", file=sys.stderr)
    app = create_app(args.db, args.web, (*LOCAL_HOSTS, *args.allow_host))
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        # argparse would exit with 2, which here means "unknown".
        self.print_usage(sys.stderr)
        self.exit(EXIT_ERROR, f"{self.prog}: {message}\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(
        prog="tallyproof",
        description="Check data extracted from financial statements.",
        epilog="Exit code: 0 pass, 1 fail, 2 unknown, 3 the input could not be read.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check an extraction")
    check.add_argument("extraction", type=Path, help="extraction as JSON")
    check.add_argument("--pdf", type=Path, help="the source document")
    check.add_argument("--ocr", metavar="LANG", help="OCR pages without text, for example slk")
    check.add_argument("--json", action="store_true", help="print the full report as JSON")
    serve = commands.add_parser("serve", help="run the review service")
    serve.add_argument("--db", type=Path, default=Path("tallyproof.db"), help="SQLite file")
    serve.add_argument("--web", type=Path, help="folder with the built review UI")
    serve.add_argument("--host", default="127.0.0.1", help="there is no authentication")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument(
        "--allow-host", action="append", default=[], help="extra Host header to accept"
    )
    args = parser.parse_args(argv)
    if args.command == "serve":
        return _serve(args)

    try:
        extraction = Extraction.model_validate_json(args.extraction.read_bytes())
        document = Document.from_pdf(args.pdf, ocr_language=args.ocr) if args.pdf else None
        report = verify(extraction, document)
        print(report.model_dump_json(indent=2) if args.json else _text(report))
    except Exception as error:
        # A broken PDF raises library specific errors; none of them may look like a verdict.
        print(f"tallyproof: {type(error).__name__}: {str(error)!a}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_CODES[report.status]
