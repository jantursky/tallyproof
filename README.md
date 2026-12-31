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
388 of 389 checks passed
```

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
| `format` | The printed text, read with the country's number and date rules, equals the value |
| `identifier` | A confirmed format or check-digit rule holds (existence is not checked) |
| `script` | Fails on words mixing Latin and Cyrillic letters |
| `sum` | A subtotal or identity adds up within the tolerance |
| `unit` | The document states the unit, and it matches |
| `period` | The two periods are in order |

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

The last two rows are blind spots: the sums still hold and every value is printed
on the page. No check ties a value to the row and column it came from. The four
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

- A pass is not proof that the value is right. `source` finds the value
  somewhere on the page. It does not know whether it came from the right row or
  column. Sums catch many such mistakes, not all.
- When a sign, bracket or currency symbol makes a printed number unclear, the
  answer is `unknown`.
- Hidden text is only partly detected: white, tiny and off-page text is ignored,
  but text drawn in invisible render mode or covered by a shape is not noticed.
- Sums are compared exactly unless you set `tolerance`. Statements rounded to
  whole units may need one.
- Identifiers without an official rule stay `unknown`.
- Czech subtotals and German sums are not built in, because no official text used
  here states them.
- Hungarian forms follow the 2015 text of the annexes. Later amendments were not
  checked.
- A printed blank cell is not recognised. A row you do not extract makes its sum
  `unknown`.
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

<table align="center">
  <tr>
    <td align="center" valign="top" width="33%">
      <a href="https://github.com/jantursky/" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/github-dark.svg">
          <img src="https://apptiary.com/projects/icons/github-light.svg" alt="GitHub Profile" width="48" height="48">
        </picture>
        <br><b>GitHub Profile</b>
      </a>
      <br><sub>Open-source repositories &amp; code</sub>
    </td>
    <td align="center" valign="top" width="33%">
      <a href="https://podcasttotranscript.com/?utm_source=tallyproof&amp;utm_medium=readme&amp;utm_campaign=other-projects&amp;utm_content=podcast-to-transcript" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/podcasttotranscript-dark.svg">
          <img src="https://apptiary.com/projects/icons/podcasttotranscript-light.svg" alt="Podcast To Transcript" width="48" height="48">
        </picture>
        <br><b>Podcast To Transcript</b>
      </a>
      <br><sub>Podcast transcripts, summaries &amp; chapters</sub>
    </td>
    <td align="center" valign="top" width="33%">
      <a href="https://loupekit.com/?utm_source=tallyproof&amp;utm_medium=readme&amp;utm_campaign=other-projects&amp;utm_content=loupekit" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/loupekit-light.svg">
          <img src="https://apptiary.com/projects/icons/loupekit-light.svg" alt="LoupeKit" width="48" height="48">
        </picture>
        <br><b>LoupeKit</b>
      </a>
      <br><sub>Tech stack, design tokens, AI code checker</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="33%">
      <a href="https://textarray.com/?utm_source=tallyproof&amp;utm_medium=readme&amp;utm_campaign=other-projects&amp;utm_content=textarray" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/textarray-light.svg">
          <img src="https://apptiary.com/projects/icons/textarray-light.svg" alt="TextArray" width="48" height="48">
        </picture>
        <br><b>TextArray</b>
      </a>
      <br><sub>Online text transformation tool</sub>
    </td>
    <td align="center" valign="top" width="33%">
      <a href="https://addonhive.com/?utm_source=tallyproof&amp;utm_medium=readme&amp;utm_campaign=other-projects&amp;utm_content=addonhive" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/addonhive-dark-v3.svg">
          <img src="https://apptiary.com/projects/icons/addonhive-light-v3.svg" alt="AddonHive" width="48" height="48">
        </picture>
        <br><b>AddonHive</b>
      </a>
      <br><sub>Addons &amp; integrations hub</sub>
    </td>
    <td align="center" valign="top" width="33%">
      <a href="https://apptiary.com/mobile/games/?utm_source=tallyproof&amp;utm_medium=readme&amp;utm_campaign=other-projects&amp;utm_content=mobile-games-and-apps" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/stores-dark-v2.svg">
          <img src="https://apptiary.com/projects/icons/stores-light-v2.svg" alt="Mobile Games &amp; Apps" width="48" height="48">
        </picture>
        <br><b>Mobile Games &amp; Apps</b>
      </a>
      <br><sub>Android &amp; iOS Applications</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="33%">
      <a href="https://jantursky.com/?utm_source=tallyproof&amp;utm_medium=readme&amp;utm_campaign=other-projects&amp;utm_content=and-more" target="_blank" rel="noopener noreferrer">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://apptiary.com/projects/icons/more-dark.svg">
          <img src="https://apptiary.com/projects/icons/more-light.svg" alt="And more" width="48" height="48">
        </picture>
        <br><b>And more</b>
      </a>
      <br><sub>More projects, writing &amp; contact</sub>
    </td>
  </tr>
</table>
<!-- PROJECTS:END -->

## License

[MIT](https://github.com/jantursky/tallyproof/blob/main/LICENSE). The test font in `tests/fonts` has its own license.
