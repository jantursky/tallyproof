"""``tallyproof check extraction.json [--pdf statement.pdf]``."""

from __future__ import annotations

import argparse
import os
import shlex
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


def _mcp(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    try:
        from .mcp_server import create_server
    except ImportError:
        print('tallyproof: mcp needs the extra: pip install "tallyproof[mcp]"', file=sys.stderr)
        return EXIT_ERROR
    if missing := [str(r) for r in args.root if not r.is_dir()]:
        parser.error(f"--root is not a folder: {', '.join(missing)}")
    create_server(args.root).run("stdio")
    return 0


def _bench(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    from .bench import run as bench
    from .llm import Complete, chat_completions, command

    countries = [c.strip().upper() for c in args.countries.split(",")]
    if unknown := set(countries) - set(bench.COUNTRIES):
        parser.error(f"no synthetic documents for {', '.join(sorted(unknown))}")
    if args.documents < 1:
        parser.error("--documents must be at least 1")
    if args.model and not args.base_url:
        parser.error("--model needs --base-url")
    if args.suite != "planted" and (args.model or args.commands or args.scan or args.json):
        parser.error(f"--suite {args.suite} takes only --documents and --seed")
    if args.suite == "invoice":
        from .bench import invoices

        print(invoices.markdown(invoices.run(args.documents, args.seed)))
        return 0
    if args.suite == "layout":
        try:
            import reportlab  # noqa: F401
        except ImportError:
            parser.error('--suite layout needs the extra: pip install "tallyproof[bench]"')
        from .bench import layouts

        print(layouts.markdown(layouts.run(args.documents, args.seed)))
        return 0
    if args.scan and not (args.model or args.commands):
        parser.error("--scan needs a model to read the images")
    if args.images and not args.scan:
        parser.error("--images needs --scan")

    models: dict[str, Complete] = {}
    for name in args.model:
        key = os.environ.get("TALLYPROOF_API_KEY")
        models[name] = chat_completions(args.base_url, name, key)
    for spec in args.commands:
        name, equals, program = spec.partition("=")
        if not equals or not shlex.split(program):
            parser.error(f"--command needs NAME=PROGRAM, not {spec!r}")
        models[name] = command(shlex.split(program))

    todo = bench.cases(countries, args.documents, args.seed)
    if models:
        results = {
            name: bench.run(todo, model, args.scan, args.images) for name, model in models.items()
        }
    else:
        results = {bench.SIMULATED: bench.run(todo)}
    print(bench.markdown(results))
    if args.json:
        args.json.write_text(bench.to_json(results), encoding="utf-8")
    silent = any(t.unanswered for r in results.values() for t in r["country"].values())
    return EXIT_ERROR if silent else 0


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
    mcp = commands.add_parser("mcp", help="run the MCP server on standard input and output")
    mcp.add_argument(
        "--root",
        type=Path,
        action="append",
        default=[],
        help="folder whose PDFs may be read, repeatable; without one no file is read",
    )
    bench = commands.add_parser("bench", help="measure the checks on synthetic documents")
    bench.add_argument("--countries", default="SK,CZ,PL,DE,HU,UA")
    bench.add_argument("--documents", type=int, default=5, help="per country and error")
    bench.add_argument("--seed", type=int, default=1)
    bench.add_argument(
        "--suite",
        choices=("planted", "layout", "invoice"),
        default="planted",
        help="layout: PDFs in harder layouts, without and with the position check; "
        "invoice: Czech invoices with planted errors",
    )
    bench.add_argument(
        "--model",
        action="append",
        default=[],
        help="model at --base-url; the key is read from TALLYPROOF_API_KEY",
    )
    bench.add_argument("--base-url", help="address of a /chat/completions service")
    bench.add_argument(
        "--command",
        action="append",
        default=[],
        dest="commands",
        metavar="NAME=PROGRAM",
        help="model run as a program: prompt on standard input, answer on standard output",
    )
    bench.add_argument(
        "--scan",
        choices=("light", "heavy"),
        help="give the model scanned page images instead of text",
    )
    bench.add_argument("--images", type=Path, help="keep the page images of --scan in this folder")
    bench.add_argument("--json", type=Path, help="also write the numbers to a file")
    args = parser.parse_args(argv)
    if args.command == "bench":
        return _bench(args, parser)
    if args.command == "mcp":
        return _mcp(args, parser)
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
