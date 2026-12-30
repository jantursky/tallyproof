---
title: Country packs
description: Which forms and identifiers Tallyproof covers for Slovakia, the Czech Republic, Poland, Germany, Hungary and Ukraine.
sidebar:
  label: Overview
  order: 0
---

A country pack holds the number and date rules, identifier checks, statement forms and unit phrases of one country.

| Pack | Built-in sums |
| --- | --- |
| [Slovakia](/country-packs/slovakia) (`SK`) | Micro, small and large unit forms |
| [Czech Republic](/country-packs/czech-republic) (`CZ`) | Two identities of decree 500/2002 |
| [Poland](/country-packs/poland) (`PL`) | Balance relation and income statement result lines |
| [Germany](/country-packs/germany) (`DE`) | None |
| [Hungary](/country-packs/hungary) (`HU`) | Parts of balance sheet "B" and the income statements |
| [Ukraine](/country-packs/ukraine) (`UA`) | Control formulas of forms 1, 2 and their small and micro variants |

## Identifiers

| Country | Can pass or fail | Fails on a wrong format, otherwise `unknown` | Always `unknown` |
| --- | --- | --- | --- |
| SK | | IČ DPH | IČO, DIČ |
| CZ | IČO, DIČ of a company | | other DIČ |
| PL | | NIP, REGON, KRS number | |
| DE | IdNr (pass only) | USt-IdNr | Steuernummer, register number |
| HU | adószám, community VAT number | cégjegyzékszám | |
| UA | | ЄДРПОУ, РНОКПП | ІПН |

IBAN can pass or fail in every country. The check covers structure and the ISO 7064 MOD 97-10 check digits, not the national account check digits inside it. The algorithm comes from the European Committee for Banking Standards, EBS204 V3.2 (August 2003, no end date stated), [still referenced by the Czech National Bank](https://www.cnb.cz/export/sites/cnb/cs/platebni-styk/.galleries/iban/download/EBS204.pdf). Lengths and structures per country come from python-stdnum, whose table is generated from the SWIFT IBAN Registry.

All sources on these pages were read on 2026-12-30. A form is applied only when the period ends on or after its start of validity.
