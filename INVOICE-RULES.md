# Czech invoice rules

Researched and approved 2027-01-01. Only rows marked **verified** become a
`pass` or `fail` (`src/tallyproof/packs/cz_invoice.py`).

## Sources

| Id | Source | Date of the source |
|---|---|---|
| S1 | [ČNB decree 169/2011 Sb.](https://www.cnb.cz/export/sites/cnb/cs/platebni-styk/.galleries/pravni_predpisy/download/vyhl_169_2011.pdf), promulgated text | 7 June 2011 |
| S2 | [GFŘ information on amendments to the VAT act, 2019](https://financnisprava.gov.cz/assets/cs/prilohy/d-novinky/2019_Informace-k-novelam-DPH.pdf) | 2019 |
| S3 | [GFŘ information on VAT rates from 1 January 2024](https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/Informace_GFR_ke_zmenam_sazeb_DPH_od_1_1_2024.pdf), č. j. 916/24/7100-30116-050822 | 12 January 2024 |
| S4 | [Financial Administration, tax system overview](https://financnisprava.gov.cz/cs/dane/danovy-system-cr/popis-systemu) | legal state on 1 January 2026 |
| S5 | [GFŘ information on invoicing rules](https://financnisprava.gov.cz/assets/cs/prilohy/d-seznam-dani/2013_Informace_GFR_k_fakturaci.PDF) | 2013 |
| S6 | [ČNB and ČBA recommendation on payment symbols](https://www.cnb.cz/export/sites/cnb/cs/platebni-styk/.galleries/pravni_predpisy/download/symboly_plat_styk.pdf) | undated (file created 2006) |
| S7 | Sources already cited in `src/tallyproof/packs/cz.py` | read 2026-12-30 |
| S8 | [Act 235/2004 Sb.](https://e-sbirka.gov.cz/sb/2004/235/2027-01-01), version in force from 2027-01-01 (amended by 180/2026 and 215/2026); e-Sbírka, Ministerstvo vnitra ČR, informative consolidated text | read 2027-01-01 |
| S9 | Older versions of the same act: [2024-01-01](https://e-sbirka.gov.cz/sb/2004/235/2024-01-01), [2025-01-01](https://e-sbirka.gov.cz/sb/2004/235/2025-01-01), [2025-07-01](https://e-sbirka.gov.cz/sb/2004/235/2025-07-01), [2026-01-01](https://e-sbirka.gov.cz/sb/2004/235/2026-01-01) | read 2027-01-01 |

S2, S3 and S5 are guidance from the tax authority, not the text of the act.

## VAT rates (act 235/2004 Sb.)

| Rule | Valid | Status | Source |
|---|---|---|---|
| Rates 21 %, 15 %, 10 % | 2019-04-01 to 2023-12-31 | verified, guidance only | S2 (rates and coefficients), S3 (15 % and 10 % end) |
| Rates 21 % and 12 % (§ 47(1)) | from 2024-01-01, in force on 2027-01-01 | verified | S8, S9 |
| The rate is the one valid when the duty to declare the tax arises (§ 47(2)): the taxable supply date, or the day an advance was received (§ 20a) | 2027-01-01 version | verified | S8 |
| Rates before 2019-04-01 | — | **not verified** | — |

Settling an advance can involve the rate of the payment date (§ 37a). All
advances since 2024-01-01 fall under the same two rates.

## Tax computation (§ 37)

| Rule | Valid | Status | Source |
|---|---|---|---|
| Method "from the base": tax = base × rate | from 2019-04-01 | verified | S2, S8 |
| Method "from the total": tax = total − total ÷ coefficient (1.21, 1.15, 1.10) | 2019-04-01 to 2023-12-31 | verified, guidance only | S2 |
| The same with coefficients 1.21 and 1.12 | from 2024-01-01 | verified | S8, S9 |
| Cash rounding of the total to whole crowns is not part of the tax base (§ 36(5)) | from 2019-04-01 | verified | S2, S8 |
| Rounding of the tax itself | — | § 37 states **no rule** | S8 |

## Bank account and IBAN

| Rule | Status | Source |
|---|---|---|
| Account: optional prefix of up to 6 digits, number of 2 to 10 digits with at least two non-zero, at most 16 digits | verified | S1 § 5 |
| Check digits: weights from the right 1, 2, 4, 8, 5, 10, 9, 7, 3, 6; sum divisible by 11; prefix and number separately | verified | S1 annex |
| Bank code has 4 digits | verified | S1 § 6 |
| IBAN: `CZ`, 2 check digits, bank code, 16-digit account (24 characters) | verified | S1 § 4 |
| Printed IBAN and printed account number name the same account | follows from S1 § 4 | verified |

S1 was read as promulgated. Later amendments were not checked. Whether a bank
code exists would need ČNB's code list, which changes and is not proposed.

## Identifiers and symbols

| Rule | Status | Source |
|---|---|---|
| IČO check digit | verified, already implemented | S7 |
| DIČ is `CZ` + IČO for a legal person, or a number assigned by the tax office | verified, already implemented | S7 |
| Variable, constant and specific symbol: digits, at most 10 | **recommendation only** | S6 |

## Invoice particulars (2027-01-01 version, S8)

| Rule | Status |
|---|---|
| § 29(1): supplier and customer names and DIČ, document number, scope and subject, issue date, supply or payment date if it differs from the issue date, unit price without tax and discount, tax base, rate, tax in CZK | verified |
| § 29(2)(c): the words „daň odvede zákazník“ when the customer must declare the tax | verified |
| § 29(3): no DIČ if none was assigned; no rate and tax on exempt supplies or when the customer declares the tax | verified |
| § 30: a simplified document is allowed up to 10 000 CZK total, not for the cases in § 30(2); § 30a lists what it may omit | verified |
| § 29 does not list a due date, variable symbol or bank account (other laws were not checked) | verified for § 29 only |

§ 29 was read in the 2027 version. Its text is longer than in the 2024 version,
so the list above is not claimed for earlier years.

## Checks

What each check does is in
[the Czech pack docs](apps/docs/docs/country-packs/czech-republic.md#invoices).
Decided 2027-01-01: a tax difference and a variable symbol outside the
recommendation are `unknown`, never `fail`.
