---
title: Slovakia
description: The SK pack covers the Úč MÚJ and Úč POD statement forms, the IČ DPH format and Slovak numbers and dates.
sidebar:
  order: 1
---

## Forms

| Form | Covers | Period end from |
| --- | --- | --- |
| `sk.uc_muj.balance_sheet`, `.income_statement`, `.statements` | Micro units, form Úč MÚJ | 2014-12-31 |
| `sk.uc_pod.balance_sheet`, `.income_statement`, `.statements` | Small, large and public-interest units, form Úč POD | 2015-01-01 |

Rows are `bs.<row>` for the balance sheet and `is.<row>` for the income statement. `.statements` adds the link between profit after tax in both statements. Columns are `current` and `previous` (net). Assets of the small and large form also have `gross` and `correction`.

## Identifiers

| Field type | What happens |
| --- | --- |
| `company_id` (IČO) | Always `unknown`. No official publication of the check digit algorithm was found. |
| `vat_id` (IČ DPH) | `fail` unless it is `SK` and ten digits. A right format is `unknown`, because the check digits are not confirmed. |
| `tax_id` (DIČ) | Always `unknown`. |
| `iban` | `pass` or `fail`. |

## Numbers, dates and units

Decimal comma, spaces between groups of three digits. A dot group such as `1.234` can be read two ways and is `unknown`. Month names are accepted in the forms of the pack's month table. Units are recognised after words such as "údaje" or "sumy": thousands of euros, whole euros or eurocents.

## Sources

Statement forms, Ministry of Finance of the Slovak Republic:

- Micro units: measure MF/15464/2013-74 as amended by MF/18008/2014-74, form Úč MÚJ (UZMUJv14). Used from 2014-12-31, no end date found.
- Small units: measure MF/23378/2014-74 as amended, form Úč POD (UZPODv14). From 2015-01-01, no end date found.
- Large and public-interest units: [measure MF/23377/2014-74](https://static.slov-lex.sk/pdf/prilohy/SK/OP/2025/25/20260101_5807145-2.pdf) as amended (last by MF/013838/2025-74), same form. From 2015-01-01, no end date found.
- [Forms and measures](https://www.mfsr.sk/sk/dane-cla-uctovnictvo/uctovnictvo-audit/uctovnictvo/legislativa-sr/opatrenia-oblasti-uctovnictva/uctovnictvo-podnikatelov/podvojne-uctovnictvo/)

Language and identifiers:

- Month names: [JÚĽŠ dictionaries](https://slovnik.juls.savba.sk); nominative and genitive also in Unicode CLDR 49.1 (released 2026-12-23).
- Numbers: JÚĽŠ [Pravidlá slovenského pravopisu](https://www.juls.savba.sk/ediela/psp2000/psp.pdf), 3rd edition (2000); CLDR 49.1.
- IČ DPH format: [Financial Administration of the Slovak Republic](https://www.financnasprava.sk/_img/pfsedit/Dokumenty_PFS/Infoservis/Aktualne_informacie/dph/2016/2016.03.21_IC_DPH_EU.pdf), 2016-03-21.

## Left out

- The IČO check digit algorithm (zákon 272/2015 §9(1) leaves it to the Statistical Office).
- IČ DPH check digits, and DIČ format and check digits.
- Rounding to whole euros, so no rounding tolerance is assumed.
- A consolidated current text of the small and micro unit measures was not reviewed.
- Month and number wording in the 2013 edition of *Pravidlá slovenského pravopisu*.
