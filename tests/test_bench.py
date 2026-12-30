import io
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from tallyproof.bench import run as bench
from tallyproof.bench.synthetic import COUNTRIES, DOCUMENT_DEFECTS, KINDS, Case, make_case
from tallyproof.cli import main
from tallyproof.llm import chat_completions, command

SILENT_BY_DESIGN = {"two rows swapped", "both years swapped"}
"""Sums still hold and every value is printed, so no check can see these."""


@pytest.mark.parametrize("country", COUNTRIES)
def test_a_clean_document_raises_no_alarm(country: str) -> None:
    for seed in range(5):
        tally = bench.run([make_case(country, None, seed)])["country"][country]
        assert (tally.errors, tally.false_alarms, tally.also_flagged) == (0, 0, 0)


@pytest.mark.parametrize("country", COUNTRIES)
@pytest.mark.parametrize("kind", KINDS)
def test_planted_errors(country: str, kind: str) -> None:
    case = make_case(country, kind, 1)
    tally = bench.score(case, case.proposed)
    assert tally.errors > 0
    assert tally.false_alarms == 0
    if kind in SILENT_BY_DESIGN:
        assert tally.missed == tally.errors
    elif kind != "identifier printed wrong":
        assert tally.missed == 0


def test_a_printed_defect_is_repeated_by_a_faithful_extractor() -> None:
    for kind in DOCUMENT_DEFECTS:
        case = make_case("CZ", kind, 1)
        assert case.defects
        assert case.proposed == case.truth


def answer(case: Case) -> str:
    return "Here it is:\n" + json.dumps(
        {
            "unit": case.truth.unit,
            "fields": [
                {"name": f.name, "value": str(f.value), "text": f.text, "page": f.page}
                for f in case.truth.fields
            ],
        }
    )


def test_a_model_is_given_only_documents_and_their_defects() -> None:
    todo = bench.cases(["CZ"], 1, 1)
    answers = {bench.prompt(case): answer(case) for case in todo}
    results = bench.run(todo, answers.__getitem__)
    assert set(results["kind"]) == {"clean", *DOCUMENT_DEFECTS}
    assert results["country"]["CZ"].missed == 0
    assert results["country"]["CZ"].unanswered == 0


def test_omitted_and_unusable_fields_are_errors() -> None:
    case = make_case("CZ", None, 1)
    data = json.loads(answer(case).partition("\n")[2])
    unusable: list[dict[str, Any]] = [{"name": "made up", "value": "1"}, {"value": 1.5}]
    data["fields"] = [*data["fields"][:-1], *unusable]
    data["unit"] = 7
    tally = bench.score(case, bench.parse_answer(case, json.dumps(data)))
    # The unusable unit is no error, because the document states it.
    assert (tally.errors, tally.failed, tally.unknown, tally.missed) == (1, 0, 1, 0)


@pytest.mark.parametrize("reply", ["no idea", "{}", '{"fields": 3}'])
def test_an_unusable_answer_is_counted_apart(reply: str) -> None:
    results = bench.run([make_case("CZ", None, 1)], lambda prompt: reply)
    tally = results["country"]["CZ"]
    assert (tally.unanswered, tally.documents, tally.correct) == (1, 0, 0)


def test_chat_completions(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[Any] = []

    def urlopen(request: Any, timeout: int) -> io.BytesIO:
        sent.append(request)
        return io.BytesIO(b'{"choices": [{"message": {"content": "hi"}}]}')

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    assert chat_completions("http://localhost:9/v1/", "m", "secret")("p") == "hi"
    assert sent[0].full_url == "http://localhost:9/v1/chat/completions"
    assert sent[0].get_header("Authorization") == "Bearer secret"
    assert json.loads(sent[0].data)["model"] == "m"
    with pytest.raises(ValueError, match="HTTP"):
        chat_completions("file:///etc", "m")


def test_command() -> None:
    echo = [sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read())"]
    assert command(echo)("Їжак 1") == "Їжак 1"


def test_bench_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "numbers.json"
    args = ["bench", "--countries", "sk", "--documents", "1", "--json", str(out)]
    assert main(args) == 0
    assert "| planted error |" in capsys.readouterr().out
    assert json.loads(out.read_text())[bench.SIMULATED]["country"]["SK"]["documents"] == 17


def test_bench_command_with_a_silent_model(capsys: pytest.CaptureFixture[str]) -> None:
    program = f"quiet={sys.executable} -c pass"
    assert main(["bench", "--countries", "CZ", "--documents", "1", "--command", program]) == 3
    assert "## quiet" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args",
    [["--countries", "XX"], ["--documents", "0"], ["--model", "m"], ["--command", "nothing"]],
)
def test_bench_command_refuses(args: list[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["bench", *args])
    assert stopped.value.code == 3
