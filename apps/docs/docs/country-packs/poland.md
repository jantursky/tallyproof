---
title: Poland
description: The PL pack checks the balance relation and income statement results of the Accounting Act, identifier formats and Polish dates.
sidebar:
  order: 3
---

## Forms

All forms need a period end of 2024-12-31 or later. The current wording of the annexes applies to financial years starting after 2023-12-31.

| Form | Checks |
| --- | --- |
| `pl.uor.balance_sheet` | `pasywa.A` = `aktywa.razem` − `pasywa.B` |
| `pl.uor.income_by_nature`, `pl.uor.income_by_function` | Result lines of annex 1 |
| `pl.uor_small.income_by_nature`, `.income_by_function` | Result lines of annex 5 |
| `pl.uor_micro.income` | Result line of annex 4 |

Income statement rows are `rzis.<letter>`.

The balance relation follows art. 3 ust. 1 pkt 29 of the act (net assets are assets less liabilities and equal equity). Reading "zobowiązania" as the whole of passive item B is the project's interpretation, not a formula printed in the act.

## Identifiers

| Field type | What happens |
| --- | --- |
| `tax_id` (NIP) | `fail` on a wrong format, otherwise `unknown`. |
| `vat_id` | The `PL` prefix is removed and the rest is treated as a NIP. |
| `company_id` (REGON or KRS) | `fail` unless it has 9, 10 or 14 digits, otherwise `unknown`. |
| `iban` | `pass` or `fail`. |

## Numbers, dates and units

Decimal comma and spaces between groups. A dot group is `unknown`. Dates with a month name such as `31 grudnia 2025 r.` are read. Units are recognised after "dane", "dane liczbowe" or "kwoty": thousands, millions or whole złoty.

## Sources

- Statements: [Ustawa o rachunkowości](https://api.sejm.gov.pl/eli/acts/DU/2026/522/text.pdf), consolidated text Dz.U. 2026 poz. 522, annexes 1, 4 and 5; wording of the annexes per Dz.U. 2024 poz. 1863.
- NIP and KRS format: [Ministry of Finance XML type definitions](http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2022/09/13/eD/DefinicjeTypy/StrukturyDanych_v12-0E.xsd).
- REGON length: Dz.U. 2026 poz. 1676, in force from 2026-12-17.
- Month names: Unicode CLDR 49.1 (nominative, genitive); locative as used in titles of official acts. Numbers: CLDR 49.1.

## Left out

- NIP and REGON check digits, and whether a KRS number has one. No official publication of the calculation was found.
- Balance sheet roll-ups, because annex 1 prints no formulas for them.
- Cash flow statements, annex 6, banks and insurers.
- A dictionary source for the locative month names.
