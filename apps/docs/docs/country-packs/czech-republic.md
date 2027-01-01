---
title: Czech Republic
description: The CZ pack checks invoices, two identities of decree 500/2002, the IČO check digit, DIČ of companies and Czech numbers and dates.
sidebar:
  order: 2
---

## Forms

Only the identities of decree 500/2002 § 4(10) are built in: assets equal liabilities, and the profit for the period in the income statement equals balance sheet row A.V. They apply to the `current` and `previous` columns. Each form needs a period end of 2024-01-01 or later.

| Form | Checks |
| --- | --- |
| `cz.500_2002.balance_sheet` | `aktiva.001` = `pasiva.001` |
| `cz.500_2002.statements_by_nature` | The above, and `vzz.055` = `pasiva.022` |
| `cz.500_2002.statements_by_function` | The above, and `vzz.033` = `pasiva.022` |

Rows are the row numbers of the Ministry of Finance code lists. Declare any subtotal you rely on in `relations`.

## Invoices

Set `"form": "cz.invoice"` and use these field names. `vat1_`, `vat2_` and so on
are the lines of the VAT summary.

| Name | Type |
| --- | --- |
| `supplier_ico`, `customer_ico` | `company_id` |
| `supplier_dic`, `customer_dic` | `vat_id` |
| `issue_date`, `supply_date`, `due_date` | `date` |
| `vat1_base`, `vat1_rate`, `vat1_tax`, `vat1_total` | `amount` |
| `total_base`, `total_tax`, `total`, `rounding` | `amount` |
| `account`, `variable_symbol` | `text` |
| `iban` | `iban` |

| Check | `pass` | `fail` | `unknown` |
| --- | --- | --- | --- |
| `vat_rate` | 21 or 12 % from 2024-01-01; 21, 15 or 10 % from 2019-04-01 | another rate | no supply date, an earlier date, or rate 0 |
| `vat_tax` | within less than 0.01 of base × rate, or of the computation from the line total | never | any other difference |
| `sum` | lines and totals add up | they do not | a part is missing, or cash rounding may apply |
| `account` | check digits right | check digits wrong | another format |
| `iban_account` | same account | another account | not a Czech IBAN |
| `variable_symbol` | never | never | not 1 to 10 digits |

`iban_account` and `variable_symbol` report nothing when there is nothing to
say. The VAT act states no rounding rule for the tax, so a difference is never a
`fail` there. The limit of 10 digits for a symbol is a bank recommendation only.

Not checked: missing mandatory particulars, whether the rate fits the goods,
whether the supplier and customer or two dates were swapped, and whether a
company or account exists. Exempt and reverse charge lines stay `unknown`.

## Identifiers

| Field type | What happens |
| --- | --- |
| `company_id` (IČO) | `pass` or `fail` on eight digits with a check digit. |
| `vat_id` (DIČ) | `fail` without the `CZ` prefix. `CZ` followed by a valid IČO is `pass`. Anything else is `unknown`. |
| `tax_id` | Always `unknown`. |
| `iban` | `pass` or `fail`. |

## Numbers, dates and units

Decimal comma and spaces between groups. A dot group such as `1.234` is `unknown`. Month names follow the pack's month table. Units are recognised after words such as "údaje" or "částky": thousands or millions of korunas, or whole korunas.

## Sources

- Statements: [decree 500/2002 Sb.](https://e-sbirka.gov.cz/sb/2002/500/2024-01-01), version in force from 2024-01-01 (amended by 443/2023). Section 4(10) states the two identities; section 4(9) says amounts are in whole thousands, or millions for very large units.
- Row numbers: [Ministry of Finance code lists](https://adisspr.mfcr.cz/dpr/adis/idpr_pub/hlib/uv_info/uv_info.faces), validity 2026.
- IČO check digit: [Ministry of Finance, "Přehled chybových hlášení ... ISP, ISPSZ a ISSPr"](https://www.mfcr.cz/assets/attachments/2026-12-10_Chybovnik-ISP-2026.pdf), version 2026-12, error EL031.
- DIČ: [Act 280/2009 Sb.](https://e-sbirka.gov.cz/sb/2009/280) section 130, version from 2026-01-01.
- Month names: [Internetová jazyková příručka](https://prirucka.ujc.cas.cz) (ÚJČ); nominative and genitive also in Unicode CLDR 49.1.
- Invoices, VAT: [act 235/2004 Sb.](https://e-sbirka.gov.cz/sb/2004/235/2027-01-01) §§ 36(5), 37 and 47, version in force from 2027-01-01; the same rates in the versions from 2024. Rates of 2019 to 2023: [GFŘ information on the 2019 amendments](https://financnisprava.gov.cz/assets/cs/prilohy/d-novinky/2019_Informace-k-novelam-DPH.pdf) and [on the 2024 rates](https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Informace_GFR_ke_zmenam_sazeb_DPH_od_1_1_2024.pdf), which are guidance.
- Invoices, account numbers: [ČNB decree 169/2011 Sb.](https://www.cnb.cz/export/sites/cnb/cs/platebni-styk/.galleries/pravni_predpisy/download/vyhl_169_2011.pdf), promulgated text.
- Numbers: [decimal comma and spaces](https://prirucka.ujc.cas.cz/?id=791), [dots between groups for money](https://prirucka.ujc.cas.cz/?id=786).

## Left out

- Subtotals. The decree lists items but states no sums. That a parent equals its children, and the `*` result lines, could only be inferred from the designations.
- DIČ assigned by the tax office, and the birth-number form used by individuals.
- The IČO algorithm comes from a Ministry of Finance system document, not from a statute.
- A new accounting act is in parliament. Decree 500/2002 may be replaced from 2028 or later, so the sources need to be checked again.
