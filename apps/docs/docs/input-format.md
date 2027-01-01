---
title: Input format
description: The extraction JSON that Tallyproof accepts, including field types, row names, relations, tolerance, unit and period.
sidebar:
  order: 2
---

The input is one JSON object. Unknown keys are rejected.

```json
{
  "country": "SK",
  "period": { "end": "2025-12-31", "previous_end": "2024-12-31" },
  "fields": [
    { "name": "iban", "type": "iban", "value": "GB82WEST12345698765432", "page": 1 },
    { "name": "bs.001.current", "type": "amount", "value": "12345", "text": "12 345", "page": 1 }
  ]
}
```

## Top level

| Key | Required | Meaning |
| --- | --- | --- |
| `country` | yes | Country pack: `SK`, `CZ`, `PL`, `DE`, `HU`, `UA`, or one you installed. |
| `fields` | yes | The extracted values. Names must be unique. |
| `form` | no | A built-in form, which brings its sums. See the [country packs](/country-packs). |
| `relations` | no | Your own sums. |
| `period` | no | `end` is required inside it. `start`, `previous_start` and `previous_end` are optional. |
| `unit` | no | `1`, `1000` or `1000000`. It is compared with what the document states. |
| `rows` | no | How a row is printed, `{ "number": "001", "label": "Cash" }`, when its name does not end with the number. Used by the `position` check. |
| `columns` | no | The header of a column as printed, such as `{ "current": "Bieżący rok" }`, when it is not the year or date of the period. |
| `tolerance` | no | How far a sum may be off, in the printed unit. The default is `0`. |

A built-in form is only used when `period.end` is given and falls inside the form's validity. Otherwise the report has a `form` result with status `unknown`.

## Fields

| Key | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Your name for the value. Amounts that take part in sums are named `<row>.<column>`. |
| `type` | yes | `amount`, `date`, `text`, `company_id`, `tax_id`, `vat_id` or `iban`. |
| `value` | yes | Canonical value: `-1234.56` for amounts, `2025-12-31` for dates. A string or an integer. |
| `text` | no | The value as printed, such as `12 345`. |
| `page` | no | Page number, starting at 1. |

Floats are rejected, so no amount is rounded on the way in. A blank value is rejected too. Give amounts as printed and do not multiply them by the unit.

Without `text`, an amount gets no `format` check, and a date gets an `unknown` one.

## Row names

Columns are usually `current` and `previous`. A balance sheet relation in some forms applies only to those two. The row part depends on the country:

| Country | Examples |
| --- | --- |
| SK | `bs.001`, `is.001` |
| CZ | `aktiva.001`, `pasiva.001`, `vzz.055` |
| PL | `aktywa.razem`, `pasywa.A`, `rzis.C` |
| HU | `merleg.F`, `er.I`, `er.01` |
| UA | `f1.1300`, `f2.2090` |

## Your own sums

A relation says that `total` equals the sum of `plus` minus the sum of `minus`. It names rows, not columns, and is checked once for every column that has one of its rows. It may also carry a `label`, and `columns` to limit where it holds.

Save this as `mini.json`:

```json
{
  "country": "SK",
  "fields": [
    { "name": "revenue.current", "type": "amount", "value": "12345", "text": "12 345", "page": 1 },
    { "name": "costs.current", "type": "amount", "value": "10000", "text": "10 000", "page": 1 },
    { "name": "profit.current", "type": "amount", "value": "2345", "text": "2 345", "page": 1 }
  ],
  "relations": [
    { "total": "profit", "plus": ["revenue"], "minus": ["costs"], "label": "profit = revenue - costs" }
  ]
}
```

Then check it against plain text instead of a PDF:

```python
from tallyproof import Document, Extraction, verify

extraction = Extraction.model_validate_json(open("mini.json", "rb").read())
document = Document.from_text("Sumy sú v eurách\nrevenue  12 345\ncosts  10 000\nprofit  2 345")
report = verify(extraction, document)

print(report.status)
for result in report.results:
    print(result.status, result.check, result.reason, result.fields)
```

The output is:

```text
unknown
pass format text_matches ('revenue.current',)
pass source found ('revenue.current',)
pass format text_matches ('costs.current',)
pass source found ('costs.current',)
pass format text_matches ('profit.current',)
pass source found ('profit.current',)
unknown unit unit_not_stated ()
pass sum sum_ok ('profit.current', 'revenue.current', 'costs.current')
```

Every value is found and the sum holds, but the text states no unit that the pack recognises, so the document stays `unknown`. In `Document.from_text`, each argument is one page and two or more spaces separate cells.

## Where the extraction comes from

Tallyproof does not extract anything. `tallyproof.llm.Extractor` is a small protocol (`extract(document, country) -> Extraction`) that you can implement around any tool you like. The checks never call it.
