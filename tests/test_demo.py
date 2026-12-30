import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from make_demo import SAMPLE, TARGET, build, draw


def test_the_demo_shows_what_the_library_really_answers() -> None:
    """Run ``scripts/make_demo.py`` after a change that alters a check result."""
    assert json.loads(TARGET.read_text(encoding="utf-8")) == json.loads(json.dumps(build()))


def test_the_committed_sample_is_the_one_the_data_was_built_from(tmp_path: Path) -> None:
    draw(tmp_path / SAMPLE.name)
    assert (tmp_path / SAMPLE.name).read_bytes() == SAMPLE.read_bytes()


def test_the_planted_mistakes_fail_and_their_corrections_pass() -> None:
    data = build()
    start, done = data["views"][""], data["views"][",".join(data["corrections"])]
    for name in data["corrections"]:
        assert next(f for f in start["fields"] if f["name"] == name)["status"] == "fail"
        assert next(f for f in done["fields"] if f["name"] == name)["status"] == "pass"
    assert done["status"] == "unknown"


def test_the_snippet_in_llms_txt_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = Path(__file__).parent.parent
    text = (root / "web" / "demo" / "llms.txt").read_text(encoding="utf-8")
    code = text.partition("```python\n")[2].partition("```")[0]
    shutil.copy(root / "examples" / "sk_micro.json", tmp_path / "extraction.json")
    shutil.copy(root / "examples" / "sk_micro.pdf", tmp_path / "statement.pdf")
    monkeypatch.chdir(tmp_path)
    exec(compile(code, "llms.txt", "exec"), {})
    assert capsys.readouterr().out.startswith("unknown")
