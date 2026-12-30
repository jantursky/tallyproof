---
title: Ukraine
description: The UA pack applies the control formulas of the State Statistics Service statement templates and Ukrainian numbers and dates.
sidebar:
  order: 6
---

## Forms

All forms need a period end of 2024-03-31 or later.

| Form | Statement |
| --- | --- |
| `ua.psbo1.balance_sheet`, `ua.psbo1.income_statement` | Forms 1 and 2 |
| `ua.psbo25_small.balance_sheet`, `.income_statement` | Small enterprise, forms 1-м and 2-м |
| `ua.psbo25_micro.balance_sheet`, `.income_statement` | Micro enterprise, forms 1-мс and 2-мс |

Rows are `f1.<code>` and `f2.<code>`. In the full income statement a profit row and its loss row form one relation, profit minus loss equals the expression, and at most one of the two may hold an amount. These rows are written without a minus sign.

## Identifiers

| Field type | What happens |
| --- | --- |
| `company_id` (ЄДРПОУ) | `fail` unless it has eight digits, otherwise `unknown`. |
| `tax_id` | Eight digits (ЄДРПОУ) or ten (РНОКПП) are `unknown`. So are other lengths from 6 to 12 digits. Anything else is `fail`. |
| `vat_id` (ІПН) | Always `unknown`. |
| `iban` | `pass` or `fail`. |

## Numbers, dates and units

Decimal comma and spaces between groups. A dot group is `unknown`. Dates such as `31 грудня 2025 року` are read. Units are recognised after "Одиниця виміру": hryvnias or thousands of hryvnias. No official rule for amounts in brackets was found, so expense rows printed that way are reported as `unknown`.

## Sources

- Statement sums: control formulas in the [XLS templates of the State Statistics Service](https://stat.gov.ua/sites/default/files/2026-06/pdf_xsd_xls_2026_1.zip) (forms 1, 2, 1-м, 2-м, 1-мс, 2-мс; Ministry of Finance orders 476 and 433 of 2013 among those cited), in use since the report for Q1 2024, no end date found.
- Identifier lengths: [National Bank of Ukraine reporting specification](https://bank.gov.ua/files/Taxonomy/Tekhnichni_Umovy_Bank.pdf).
- Month names: Unicode CLDR 49.1 (nominative, genitive); locative as used in National Bank of Ukraine inflation reports. Numbers: CLDR 49.1. Dates in words: Cabinet of Ministers resolution 55 of 2018.

## Left out

- The text of НП(С)БО 1 and 25 could not be opened, so their validity is not confirmed.
- "Of which" rows (`>=` controls), checks across forms 1 and 2, and the insurers' row 2010.
- The micro-form result row 2350, where the form label and the control list give row 2310 opposite signs.
- Check digits of ЄДРПОУ, РНОКПП and ІПН.
