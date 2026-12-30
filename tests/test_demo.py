import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from make_demo import TARGET, build


def test_the_demo_shows_what_the_library_really_answers() -> None:
    """Run ``scripts/make_demo.py`` after a change that alters a check result."""
    assert json.loads(TARGET.read_text(encoding="utf-8")) == json.loads(json.dumps(build()))


def test_the_planted_mistakes_fail_and_their_corrections_pass() -> None:
    data = build()
    start, done = data["views"][""], data["views"][",".join(data["corrections"])]
    for name in data["corrections"]:
        assert next(f for f in start["fields"] if f["name"] == name)["status"] == "fail"
        assert next(f for f in done["fields"] if f["name"] == name)["status"] == "pass"
    assert done["status"] == "unknown"
