<p align="center">
  <img src="https://raw.githubusercontent.com/jantursky/tallyproof/main/.github/assets/banner.svg" alt="Tallyproof: checks for extracted financial data, with pass, fail and unknown verdicts" width="420">
</p>

# Document Check: Tallyproof

[![CI](https://github.com/jantursky/tallyproof/actions/workflows/ci.yml/badge.svg)](https://github.com/jantursky/tallyproof/actions/workflows/ci.yml)
[![Coverage](https://codecov.io/gh/jantursky/tallyproof/graph/badge.svg)](https://codecov.io/gh/jantursky/tallyproof)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/jantursky/tallyproof/blob/main/LICENSE)

Tallyproof checks data that an LLM extracted from financial statements. It does
not trust the model: every check is deterministic and answers `pass`, `fail` or
`unknown`, with a reason and the place in the document. `unknown` is never turned
into `pass`. It runs offline and calls no model.

Country packs: Slovakia, the Czech Republic, Poland, Germany, Hungary and Ukraine.

On 2026-12-31 two models read 90 synthetic statements as poor scans (skewed,
noisy, stamped). Haiku 5.5 misread 101 values and Sonnet 5.6 misread 29. Counting
72 more errors printed in the documents, the checks reported all but two errors
in each run as `fail` or `unknown`. These are our own synthetic documents, not
real statements: [how it was measured](#benchmark).

[Demo](https://tallyproof-delta.vercel.app) · [Docs](https://tallyproof-docs.vercel.app) · [Changelog](https://github.com/jantursky/tallyproof/blob/main/CHANGELOG.md)

<a href="https://tallyproof-delta.vercel.app">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/jantursky/tallyproof/main/.github/assets/review-dark.png">
    <img src="https://raw.githubusercontent.com/jantursky/tallyproof/main/.github/assets/review-light.png" alt="The review page: a sample balance sheet with one amount marked, next to the queue of three values that need a look">
  </picture>
</a>

## Quickstart

Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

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

The example is a synthetic Slovak micro-unit statement:

```
Document: UNKNOWN
  UNKNOWN identifier/rule_unverified ico: no official publication of the IČO check digit algorithm was found
554 of 555 checks passed
```

It ends `UNKNOWN` on purpose. Every value is found, sits in its row and column,
and every sum holds. The one open check is the company ID (IČO): no official
publication of its check digit algorithm was found, so Tallyproof will not pass
it, and one `unknown` keeps the whole document from passing.

Add `--json` for the full report. Exit code: `0` pass, `1` fail, `2` unknown,
`3` the input could not be read.

## Input

```json
{
  "country": "SK",
  "form": "sk.uc_muj.statements",
  "period": { "end": "2025-12-31", "previous_end": "2024-12-31" },
  "fields": [
    { "name": "iban", "type": "iban", "value": "GB82WEST12345698765432", "page": 1 },
    { "name": "bs.001.current", "type": "amount", "value": "12345", "text": "12 345", "page": 1 }
  ]
}
```

- `value` is canonical (`-1234.56`, `2025-12-31`) and a string or an integer.
  Floats are rejected. `text` is what is printed.
- Amounts are given as printed, not multiplied by the unit.
- Field types: `amount`, `date`, `text`, `company_id`, `tax_id`, `vat_id`, `iban`.
- Amounts are named `<row>.<column>`; columns are usually `current` and `previous`.
- `relations` declares your own sums:
  `{ "total": "a", "plus": ["b", "c"], "minus": [] }`.
- `tolerance` is how far a sum may be off. The default is `0`.
- `unit` (1, 1000 or 1000000) is compared with what the document states.

## From Python

```python
from tallyproof import Document, Extraction, verify

extraction = Extraction.model_validate_json(open("examples/sk_micro.json", "rb").read())
report = verify(extraction, Document.from_pdf("examples/sk_micro.pdf"))

for result in report.results:
    if result.status != "pass":
        print(result.check, result.reason, result.message, result.evidence)
```

## What is checked

| Check | Pass means |
| --- | --- |
| `source` | The value is printed in the document, on the stated page |
| `position` | The amount sits in its row and under its column header (PDF only) |
| `format` | The printed text, read with the country's number and date rules, equals the value |
| `identifier` | A confirmed format or check-digit rule holds (existence is not checked) |
| `script` | Fails on words mixing Latin and Cyrillic letters |
| `sum` | A subtotal or identity adds up within the tolerance |
| `unit` | The document states the unit, and it matches |
| `period` | The two periods are in order |

### Row and column

For an amount named `<row>.<column>` read from a PDF, `position` looks for the
row by the number printed on it (`bs.001` is row `001`) or by its label, and for
the column by the header above it: the year or date of `period`. It never assumes
that the left column is the current one.

It fails when the value is clearly in another row or column, and is `unknown`
when that cannot be told. Where a name does not carry the row number, or the
headers are words, say so in the input:

```json
{
  "rows": { "pasywa.A": { "label": "Kapitał własny" } },
  "columns": { "current": "Bieżący rok", "previous": "Poprzedni rok" }
}
```

Plain text input has no real page layout, so it gets no `position` result.

## Forms

| Form | Sums |
| --- | --- |
| `sk.uc_muj.balance_sheet`, `.income_statement`, `.statements` | Rows of the micro-unit form Úč MÚJ |
| `sk.uc_pod.balance_sheet`, `.income_statement`, `.statements` | Rows of the small and large unit form Úč POD |
| `cz.500_2002.balance_sheet`, `.statements_by_nature`, `.statements_by_function` | Only the identities of decree 500/2002 § 4(10) |
| `pl.uor.balance_sheet` | Equity equals assets less liabilities |
| `pl.uor.income_by_nature`, `.income_by_function`, `pl.uor_small.*`, `pl.uor_micro.income` | Result lines of annexes 1, 4 and 5 |
| `hu.c2000.balance_sheet_b` | Rows F and G of balance sheet "B" |
| `hu.c2000.income_by_nature`, `.income_by_function` | Subtotals of the income statement |
| `ua.psbo1.*`, `ua.psbo25_small.*`, `ua.psbo25_micro.*` | Control formulas of forms 1, 2, 1-м, 2-м, 1-мс, 2-мс |

Germany has no built-in sums. Declare them in `relations`.

The Czech pack also checks invoices (`"form": "cz.invoice"`): VAT rates by the
supply date, tax and totals, account number check digits and the IBAN against
the account. The field names and what is left out are in the
[Czech pack docs](apps/docs/docs/country-packs/czech-republic.md#invoices).

| Country | Row names |
| --- | --- |
| SK | `bs.001`, `is.001` |
| CZ | `aktiva.001`, `pasiva.001`, `vzz.055` |
| PL | `aktywa.razem`, `pasywa.A`, `rzis.C` |
| HU | `merleg.F`, `er.I`, `er.01` |
| UA | `f1.1300`, `f2.2090` |

Sources and validity dates are in the docstrings of `src/tallyproof/packs/`.

### Identifiers

| Country | Can pass or fail | Fails on a wrong format, otherwise `unknown` | Always `unknown` |
| --- | --- | --- | --- |
| SK | | IČ DPH | IČO, DIČ |
| CZ | IČO, DIČ of a company | | other DIČ |
| PL | | NIP, REGON, KRS number | |
| DE | IdNr (pass only) | USt-IdNr | Steuernummer, register number |
| HU | adószám, community VAT number | cégjegyzékszám | |
| UA | | ЄДРПОУ, РНОКПП | ІПН |

IBAN can pass or fail in every country.

A pack is a `tallyproof.Pack` registered in the `tallyproof.packs` entry point
group, so other packages can add countries.

## Review service

A web page for reviewing results: the PDF on the left, a queue of the values
that do not pass on the right. Confirm a value or correct it. A correction runs the checks again. A
confirmation never changes a verdict. The model's original value is kept, and
each action goes into an append-only, hash-chained log in SQLite.

```bash
docker build -t tallyproof .
docker run --rm -p 127.0.0.1:8000:8000 -v tallyproof:/data tallyproof
```

Then open http://127.0.0.1:8000 and upload a PDF with its extraction JSON, for
example the two `sk_micro` files in `examples/`.

Without Docker, from a clone:

```bash
(cd web && npm ci && npm run build)
uv run --extra server tallyproof serve --web web/dist
```

The service has no login. Keep it on your own machine, or put it behind
something that authenticates. Reviewer names are whatever people type, and
the hash chain does not show that the newest log entries were removed, and
anyone who can write to the database file can rebuild all of it.

## MCP server

The same checks as tools for an MCP client, over standard input and output. It
reads only PDF files under the folders given with `--root`. In Claude Code, from
a clone:

```bash
claude mcp add tallyproof -- uv run --directory /path/to/tallyproof --extra mcp tallyproof mcp --root /path/to/statements
```

The server sends nothing anywhere, but its answers quote the document and go to
the model your client uses. [Setup and tools](https://tallyproof-docs.vercel.app/mcp).

## Benchmark

`tallyproof bench` makes small synthetic statements for the six countries,
plants one error in each and counts what the checks do with it. It needs no
model and no network.

```bash
tallyproof bench --documents 10
```

With the errors simulated, 10 documents per country and error gave these results
(version 1.0.0). "Caught" means the wrong value was reported as `fail` or sent to
review as `unknown`.

| Planted error | Caught |
|---|---|
| a digit changed or swapped, sign flipped, value multiplied by 1000 | all |
| value taken from the other year | all |
| wrong date, lost diacritics, wrong unit, changed identifier or IBAN | all |
| subtotal, profit or IBAN printed wrong in the document | all |
| identifier printed wrong in the document | 56 of 60 |
| two rows of one sum swapped | none |
| current and previous year swapped as a whole | none |

This run uses plain text, where the last two rows are blind spots: the sums still
hold and every value is printed on the page. On a PDF the `position` check covers
them, which the layout suite measures:

```bash
tallyproof bench --suite layout --documents 10   # needs tallyproof[bench]
```

It draws real PDFs in 11 layouts. 10 documents per country, without and with the
position check:

| Planted error | Errors | `fail` | sent to review | missed |
|---|---|---|---|---|
| two rows swapped | 1320 | 0 / 1320 | 0 / 0 | 1320 / 0 |
| current and previous swapped on one row | 1320 | 1320 / 1320 | 0 / 0 | 0 / 0 |
| current and previous swapped everywhere | 13200 | 0 / 12000 | 0 / 1200 | 13200 / 0 |
| value of another row | 660 | 660 / 660 | 0 / 0 | 0 / 0 |

No false alarm either way. The position check could not decide 9.1 % of the right
amounts, all in the layout whose column headers are words ("Current period") and
no `columns` were given: there every swap is only sent to review. In the other ten
layouts it decided every right amount. The layouts were made together with the
check.

We also ran it on 11 real Slovak statements, as the register renders them from
the filed data. All 1423 amounts passed the position check, and of 716 planted
swaps 713 were reported `fail` and 3 `unknown`. The code was adjusted on these
same statements, and all use two form templates, so expect worse on other
documents. The four
missed identifiers are Hungarian tax numbers with a changed digit outside the
part that has a check digit. Clean documents raised no false alarm. When one
value in a sum is wrong, the other values of that sum fail with it, so a
reviewer sees more fields than the wrong one.

To measure a model, give it the same documents. The errors counted are then its
own, plus the ones printed wrong in the document:

```bash
TALLYPROOF_API_KEY=... tallyproof bench --base-url https://host/v1 --model name
tallyproof bench --command "name=./ask-model.sh"   # prompt on stdin, answer on stdout
```

Both send the synthetic documents to the service you name, and a hosted model
may charge for it. Without `--scan` the documents are plain text. PDF reading and
OCR are not measured, and the sums are declared by the benchmark, not taken from
the official forms. Treat the numbers as a regression measure, not as accuracy on real
statements.

The model can also get page images instead of text. Each statement is then drawn
as a ruled table with a column of note numbers. `light` is a clean page. `heavy`
is a small, skewed and noisy JPEG with a stamp and a signature over some of the
amounts.

```bash
tallyproof bench --scan heavy --images pages --command "name=./ask-model.sh"
```

A `/chat/completions` service receives the images with the prompt. A program
named with `--command` gets their file paths and has to open them itself. The
checks still compare with the exact text of the page, so this measures how well
the model reads and what the checks catch after that. It does not measure OCR.

On 2026-12-31 two models read the same documents, 3 per country, 90 documents
each:

| Model | Fields extracted right | Printed errors reported `fail` | sent to review | missed | False alarms |
|---|---|---|---|---|---|
| claude-haiku-5-5 | 1980 of 1980 | 58 of 72 | 12 | 2 | 0 |
| claude-sonnet-5-6 | 1980 of 1980 | 58 of 72 | 12 | 2 | 0 |

Neither model made an extraction error, so these documents do not tell the two
apart, and the run says nothing about how often a model is wrong on a real
statement. The 72 errors are the ones printed wrong in the documents. Both
missed ones are Hungarian tax numbers. 48 correct values came back `unknown`.

The same two models then read the statements as `--scan heavy` page images, again
3 per country. A reading error is a value the model got wrong. The 72 errors
printed in the documents come on top.

| Model | Reading errors | All errors | reported `fail` | sent to review | missed | False alarms | Right values that fail with a wrong one |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 101 | 173 | 159 | 12 | 2 | 1 | 136 |
| claude-sonnet-5-6 | 29 | 101 | 87 | 12 | 2 | 0 | 0 |

The pages hold 2160 values. For each model the checks reported all errors but two as `fail` or
`unknown`, and the two they missed are again Hungarian tax numbers. This relies
on the benchmark's own sums, which cover the amounts. On a real statement, a
misread value outside every sum can still pass if the same text is found
elsewhere on the page. `light` was not measured.

## Scans

```sh
uv sync --extra ocr
uv run tallyproof check extraction.json --pdf scan.pdf --ocr slk
```

This needs [Tesseract](https://tesseract-ocr.github.io/) and its language data
(`slk`, `ces`, `pol`, `deu`, `hun`, `ukr`). OCR can miss text, so a value it
does not find on a scan is `unknown`.

## Limitations

- A pass is not proof that the value is right. `position` ties an amount to its
  row and column only on a PDF, and only for names such as `<row>.<column>`.
  Other values are only searched for on the page.
- `position` reads headers in words only for the Slovak forms. Elsewhere they
  need `columns`, and a header split over two lines is read only where the table
  is ruled. It is `unknown` when a row number appears twice. On OCR pages it
  never fails.
- When a sign, bracket or currency symbol makes a printed number unclear, the
  answer is `unknown`.
- Hidden text is only partly detected: white, tiny and off-page text is ignored,
  but text drawn in invisible render mode or covered by a shape is not noticed.
- Sums are compared exactly unless you set `tolerance`. Statements rounded to
  whole units may need one.
- Identifiers without an official rule stay `unknown`.
- Czech subtotals and German sums are not built in, because no official text used
  here states them.
- Czech invoices: a supplier swapped with the customer, or one date swapped with
  another, is not caught. A wrong tax is only sent to review, because the VAT
  act states no rounding rule. Missing mandatory particulars are not checked.
- Hungarian forms follow the 2015 text of the annexes. Later amendments were not
  checked.
- A blank cell counts as zero only in the sums of a form that names its tables
  (the Slovak ones), on a ruled PDF. Otherwise a row you do not extract makes
  its sum `unknown`.
- Layout handling is simple: rotated pages, multi-column text and merged cells
  may not be read correctly.
- Only the forms listed above are covered. Abbreviated and consolidated
  statements, cash flow and changes in equity are not.
- This is not accounting, audit or legal advice.
- What is left out, and why: [TODO.md](https://github.com/jantursky/tallyproof/blob/main/TODO.md).

## Similar projects

- [fieldproof](https://github.com/antonsoo/fieldproof): links extracted fields to
  the words they came from, with a review interface.
- [groundgate](https://github.com/mohanraj00/groundgate): admits, flags or rejects
  extracted facts and keeps receipts.
- [python-stdnum](https://github.com/arthurdejong/python-stdnum): validates many
  national identifiers. Tallyproof uses it (LGPL-2.1-or-later).

## Development

```sh
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest
```

<!-- PROJECTS:START -->
## Other Projects & Products

[GitHub Profile](https://github.com/jantursky/) ·
[Podcast To Transcript](https://podcasttotranscript.com/?utm_source=tallyproof&utm_medium=readme&utm_campaign=other-projects&utm_content=podcast-to-transcript) ·
[LoupeKit](https://loupekit.com/?utm_source=tallyproof&utm_medium=readme&utm_campaign=other-projects&utm_content=loupekit) ·
[TextArray](https://textarray.com/?utm_source=tallyproof&utm_medium=readme&utm_campaign=other-projects&utm_content=textarray) ·
[AddonHive](https://addonhive.com/?utm_source=tallyproof&utm_medium=readme&utm_campaign=other-projects&utm_content=addonhive) ·
[Mobile Games & Apps](https://apptiary.com/mobile/games/?utm_source=tallyproof&utm_medium=readme&utm_campaign=other-projects&utm_content=mobile-games-and-apps) ·
[And more](https://jantursky.com/?utm_source=tallyproof&utm_medium=readme&utm_campaign=other-projects&utm_content=and-more)
<!-- PROJECTS:END -->

## License

[MIT](https://github.com/jantursky/tallyproof/blob/main/LICENSE). The test font in `tests/fonts` has its own license.
