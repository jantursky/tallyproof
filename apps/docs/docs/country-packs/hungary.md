---
title: Hungary
description: The HU pack checks subtotals from the 2015 annexes of the Accounting Act, the adószám check digit and Hungarian dates.
sidebar:
  order: 5
---

## Forms

All forms need a period end of 2016-12-31 or later. They follow the annexes as replaced in 2015. Later amendments were **not** checked, so this is not a verified current consolidated text.

| Form | Checks |
| --- | --- |
| `hu.c2000.balance_sheet_b` | Rows F and G of balance sheet "B" |
| `hu.c2000.income_by_nature`, `.income_by_function` | Subtotals of the income statement |

Rows look like `merleg.F`, `er.I` or `er.01`.

## Identifiers

| Field type | What happens |
| --- | --- |
| `tax_id` (adószám) | Eleven digits. `pass` or `fail` on the check digit; `unknown` when the calculation gives 10. |
| `vat_id` | `HU` and eight digits, checked the same way. |
| `company_id` (cégjegyzékszám) | `fail` unless it is ten digits starting with a court 01 to 20, otherwise `unknown`. |
| `iban` | `pass` or `fail`. |

## Numbers, dates and units

Decimal comma and spaces between groups. A dot group is `unknown`. Dates are year first, for example `2025. december 31.`, with common suffixes. Units are recognised after "adatok": forints, thousands or millions of forints.

## Sources

- Statements: [annexes of Act C of 2000 on Accounting as replaced by Act CI of 2015](https://magyarkozlony.hu/hivatalos-lapok/f376aeab6ab52c3920968088cb8206225534c35e/dokumentumok/7e2de93ff7e71121b7fa81a939aca74677ce3f3e/letoltes) (Magyar Közlöny 2015/97), for business years from 2016.
- Units: section 20(2) of the Act. This section and decree 24/2006 were read as first promulgated.
- Adószám check digit: [NAV developer recommendation for invoicing software](https://nav.gov.hu/pfile/file?path=%2Fado%2Fafa%2FSzamlazo_Fejlesztoi_Ajanlas_v1.0).
- Community VAT number: NAV leaflet 27, 2026-01-29.
- Cégjegyzékszám: decree 24/2006 (V. 18.) IM section 9.
- Dates: [Hungarian Academy of Sciences, AkH 12](https://helyesiras.mta.hu/helyesiras/default/akh12), sections 295 to 297; Unicode CLDR 49.1.

## Left out

- A current consolidated text of Act C of 2000.
- Sums of balance sheet "A", which prints none.
- The adószám check digit when the calculation gives 10.
