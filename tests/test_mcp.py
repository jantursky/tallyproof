"""The contract of the MCP tools: their schemas, their answers and what they refuse."""

import asyncio
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest
from mcp import Client, StdioServerParameters

from tallyproof.cli import main
from tallyproof.mcp_server import create_server

EXAMPLES = Path(__file__).parent.parent / "examples"


def sample() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((EXAMPLES / "sk_micro.json").read_text(encoding="utf-8"))
    return data


@pytest.fixture
def root(tmp_path: Path) -> Path:
    folder = tmp_path / "allowed"
    folder.mkdir()
    shutil.copy(EXAMPLES / "sk_micro.pdf", folder / "statement.pdf")
    shutil.copy(EXAMPLES / "sk_micro.pdf", tmp_path / "outside.pdf")
    return folder


def call(roots: list[Path], name: str, arguments: dict[str, Any]) -> Any:
    async def run() -> Any:
        async with Client(create_server(roots)) as client:
            return await client.call_tool(name, arguments)

    return asyncio.run(run())


def check(roots: list[Path], **arguments: Any) -> Any:
    return call(roots, "verify_extraction", {"extraction": sample(), **arguments})


def refusal(result: Any) -> str:
    assert result.is_error
    assert result.structured_content is None
    text: str = result.content[0].text
    return text


def test_the_tools_and_their_schemas() -> None:
    async def run() -> Any:
        async with Client(create_server([])) as client:
            return await client.list_tools()

    tools = {t.name: t for t in asyncio.run(run()).tools}
    assert set(tools) == {"verify_extraction", "list_packs"}
    verify = tools["verify_extraction"]
    assert verify.input_schema["required"] == ["extraction"]
    assert set(verify.input_schema["properties"]) == {
        "extraction",
        "pdf_path",
        "ocr_language",
        "include_passed",
        "limit",
    }
    assert set(verify.output_schema["required"]) == {
        "status",
        "unit",
        "checks",
        "fields",
        "results",
        "problem_fields",
        "left_out",
    }
    assert verify.output_schema["$defs"]["Status"]["enum"] == ["pass", "fail", "unknown"]
    assert "Extraction" in json.dumps(verify.input_schema)
    assert tools["list_packs"].output_schema
    assert all(t.annotations and t.annotations.read_only_hint for t in tools.values())


@pytest.mark.parametrize("path", ["statement.pdf", "absolute"])
def test_the_sample_is_verified(root: Path, path: str) -> None:
    given = str(root / "statement.pdf") if path == "absolute" else path
    result = check([root], pdf_path=given)
    assert not result.is_error
    answer = result.structured_content
    assert answer["status"] == "unknown"
    assert answer["checks"] == {"passed": 554, "failed": 0, "unknown": 1}
    assert [r["reason"] for r in answer["results"]] == ["rule_unverified"]
    assert [f["name"] for f in answer["problem_fields"]] == ["ico"]
    assert answer["left_out"] == 0


def test_fails_come_first_and_the_limit_is_reported(root: Path) -> None:
    extraction = sample()
    next(f for f in extraction["fields"] if f["name"] == "bs.005.current")["value"] = "1"
    result = call(
        [root],
        "verify_extraction",
        {"extraction": extraction, "pdf_path": "statement.pdf", "limit": 1},
    )
    answer = result.structured_content
    assert answer["status"] == "fail"
    assert [r["status"] for r in answer["results"]] == ["fail"]
    assert answer["left_out"] > 0
    # The counts include what the limit left out, among them the IČO.
    assert answer["checks"]["unknown"] >= 1


def test_passed_checks_on_request(root: Path) -> None:
    answer = check([root], pdf_path="statement.pdf", include_passed=True, limit=1000)
    assert len(answer.structured_content["results"]) == 555


def test_without_a_pdf_nothing_about_the_source_passes() -> None:
    answer = check([]).structured_content
    assert answer["status"] == "unknown"
    assert answer["checks"]["unknown"] > 100


@pytest.mark.parametrize(
    "path",
    [
        "../outside.pdf",
        "{outside}",
        "link.pdf",
        "folder-link/outside.pdf",
        "missing.pdf",
        "notes.txt",
        "disguised.pdf",
        ".",
        "pipe.pdf",
        "bad\0name.pdf",
    ],
)
def test_every_other_path_is_refused_alike(root: Path, path: str) -> None:
    (root / "link.pdf").symlink_to(root.parent / "outside.pdf")
    (root / "folder-link").symlink_to(root.parent)
    (root / "notes.txt").write_text("secret")
    (root / "disguised.pdf").symlink_to(root / "notes.txt")
    os.mkfifo(root / "pipe.pdf")
    given = path.replace("{outside}", str(root.parent / "outside.pdf"))
    message = refusal(check([root], pdf_path=given))
    assert message.endswith("not a readable PDF under an allowed folder")


def test_no_root_means_no_file(root: Path) -> None:
    assert "--root" in refusal(check([], pdf_path=str(root / "statement.pdf")))


def test_a_large_or_broken_file_is_not_a_verdict(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (root / "broken.pdf").write_bytes(b"not a pdf")
    assert "cannot be read" in refusal(check([root], pdf_path="broken.pdf"))
    monkeypatch.setattr("tallyproof.mcp_server.MAX_PDF_BYTES", 10)
    assert "larger than" in refusal(check([root], pdf_path="statement.pdf"))


@pytest.mark.parametrize(
    "arguments",
    [
        {"extraction": {"country": "XX", "fields": []}},
        {"extraction": {"country": "SK", "fields": [{"name": "a", "type": "amount"}]}},
        {"extraction": {"country": "SK", "fields": [], "extra": 1}},
        {"extraction": {"country": "SK", "fields": []}, "ocr_language": "--psm 0"},
        {"extraction": {"country": "SK", "fields": []}, "limit": 0},
        {},
    ],
)
def test_bad_input_is_an_error(arguments: dict[str, Any]) -> None:
    refusal(call([], "verify_extraction", arguments))


def test_repeated_names_are_refused() -> None:
    field = {"name": "a", "type": "amount", "value": "1"}
    arguments = {"extraction": {"country": "SK", "fields": [field, field]}}
    assert "unique" in refusal(call([], "verify_extraction", arguments))


def test_packs_are_listed() -> None:
    answer = call([], "list_packs", {}).structured_content
    assert "amount" in answer["field_types"]
    slovak = next(p for p in answer["packs"] if p["country"] == "SK")
    assert "sk.uc_muj.statements" in [f["name"] for f in slovak["forms"]]


def test_the_command_speaks_over_standard_input_and_output(root: Path) -> None:
    server = StdioServerParameters(
        command=sys.executable,
        args=["-c", "from tallyproof.cli import main; main()", "mcp", "--root", str(root)],
    )

    async def run() -> Any:
        async with Client(server, read_timeout_seconds=60) as client:
            return await client.call_tool(
                "verify_extraction", {"extraction": sample(), "pdf_path": "statement.pdf"}
            )

    assert asyncio.run(run()).structured_content["status"] == "unknown"


def test_a_root_has_to_be_a_folder(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["mcp", "--root", str(tmp_path / "nothing")])
    assert stopped.value.code == 3
