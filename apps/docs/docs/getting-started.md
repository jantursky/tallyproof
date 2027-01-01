---
title: Getting started
description: Install Tallyproof from the repository, check the bundled Slovak example, and call it from Python.
sidebar:
  order: 1
---

You need Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

## Run the example

```sh
uv add tallyproof      # or: pip install tallyproof
```

To try it on the sample statement, clone the repository:

```sh
git clone https://github.com/jantursky/tallyproof
cd tallyproof
uv sync
uv run tallyproof check examples/sk_micro.json --pdf examples/sk_micro.pdf
```

The example is a synthetic Slovak micro-unit statement. Every name and number in it is invented. The output is:

```text
Document: UNKNOWN
  UNKNOWN identifier/rule_unverified ico: no official publication of the IČO check digit algorithm was found
554 of 555 checks passed
```

The document as a whole is `unknown` because one check could not be decided: no official description of the Slovak IČO check digit was found, so Tallyproof will not pass or fail it.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | pass |
| `1` | fail |
| `2` | unknown |
| `3` | the input or the command line could not be read |

Add `--json` to get the full report instead of the summary:

```sh
uv run tallyproof check examples/sk_micro.json --pdf examples/sk_micro.pdf --json > report.json
```

The command exits with code 2 for this example, so a script running with `set -e` stops here.

## From Python

Run this from the repository root with `uv run python`:

```python
from tallyproof import Document, Extraction, verify

extraction = Extraction.model_validate_json(open("examples/sk_micro.json", "rb").read())
report = verify(extraction, Document.from_pdf("examples/sk_micro.pdf"))

for result in report.results:
    if result.status != "pass":
        print(result.check, result.reason, result.message, result.evidence)
```

## Scans

Pages without a text layer can be read with OCR:

```sh
uv sync --extra ocr
uv run tallyproof check extraction.json --pdf scan.pdf --ocr slk
```

Replace `extraction.json` and `scan.pdf` with your own files. This needs [Tesseract](https://tesseract-ocr.github.io/) and its language data (`slk`, `ces`, `pol`, `deu`, `hun`, `ukr`). OCR can miss text, so a value that is not found on a scan is `unknown`, not `fail`.
