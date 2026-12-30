---
title: Writing your own pack
description: Add a country to Tallyproof with a locale, identifier rules, forms and unit phrases, and register it as an entry point.
sidebar:
  order: 5
---

A pack is a `tallyproof.Pack`. Other Python packages can add countries without changing Tallyproof.

| Part | Type | Meaning |
| --- | --- | --- |
| `code` | `str` | Country code. |
| `locale` | `Locale` | Decimal mark, thousands separators, month names, date patterns. |
| `identifiers` | mapping | Field type to a function `str -> Verdict`. A type without one is `unknown`. |
| `forms` | mapping | Form name to `Form`: source, sums, validity dates, exclusive row pairs. |
| `units` | tuple | `(pattern, multiplier)` pairs for phrases that state the unit. |

## Example

The pack below is for an invented country, `XX`. Its identifier rule and form are made up to show the shape. Put it in `tallyproof_xx/__init__.py`.

```python
import re

from tallyproof import Form, Pack, Relation, Status, Verdict
from tallyproof.locales import Locale, month_table
from tallyproof.packs.common import check_iban, units


def check_company_id(value: str) -> Verdict:
    if re.fullmatch(r"[0-9]{6}", value):
        return Verdict(Status.UNKNOWN, "rule_unverified", "six digits; no check digit rule")
    return Verdict(Status.FAIL, "format", f"six digits expected: {value!r}")


PACK = Pack(
    code="XX",
    locale=Locale(
        decimal=".",
        groups=(",",),
        months=month_table(
            "January February March April May June July August September October November December"
        ),
    ),
    identifiers={"company_id": check_company_id, "iban": check_iban},
    forms={
        "xx.demo.income": Form(
            source="Invented for this example",
            relations=(Relation(total="profit", plus=("revenue",), minus=("costs",)),),
            valid_from="2025-01-01",
        ),
    },
    units=units("amounts", (r"in\s+thousands", 1000), (r"in\s+euros", 1)),
)
```

## Register it

In the `pyproject.toml` of your package, add the pack to the `tallyproof.packs` entry point group. The entry point name is the country code in lower case.

```toml
[project]
name = "tallyproof-xx"
version = "0.1.0"
dependencies = ["tallyproof"]

[project.entry-points."tallyproof.packs"]
xx = "tallyproof_xx:PACK"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Tallyproof is installed from its repository, so install it and your pack into the same environment:

```sh
pip install "tallyproof @ git+https://github.com/jantursky/tallyproof" -e ./tallyproof-xx
```

## Try it

Passing `pack=` to `verify` works without registering anything:

```python
from tallyproof import Document, Extraction, verify
from tallyproof_xx import PACK

extraction = Extraction.model_validate(
    {
        "country": "XX",
        "form": "xx.demo.income",
        "period": {"end": "2025-12-31"},
        "fields": [
            {"name": "revenue.current", "type": "amount", "value": "1500", "text": "1,500"},
            {"name": "costs.current", "type": "amount", "value": "1000", "text": "1,000"},
            {"name": "profit.current", "type": "amount", "value": "400", "text": "400"},
        ],
    }
)
document = Document.from_text(
    "amounts in euros  period end 2025-12-31\nrevenue  1,500\ncosts  1,000\nprofit  400"
)

for result in verify(extraction, document, pack=PACK).results:
    if result.status != "pass":
        print(result.status, result.check, result.reason, result.message)
```

The sum fails, because 1500 less 1000 is not 400.

## Rules worth keeping

- Ship a rule only when you can name an official publication for it, with its validity dates, in the docstring.
- Return `unknown` when you cannot decide. A check-digit test without an official source should not pass or fail anything.
- Write unit phrases so that a currency word in running text does not match. `units()` requires a lead-in word or a line of its own.
