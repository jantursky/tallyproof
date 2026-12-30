# TODO

These rules are not implemented because no official source was found that states
them. Each one is reported as `unknown` or not checked at all.
Researched 2026-12-30.

## Slovakia
- IČO check-digit algorithm (zákon 272/2015 §9(1) leaves it to the Statistical Office).
- IČ DPH check digits. Only the format (`SK` + 10 digits) is confirmed.
- DIČ format and check digits.
- How amounts are rounded to whole euros, so no rounding tolerance is assumed.
- Consolidated current text of the small and micro unit measures.
- Month and number wording in the 2013 edition of *Pravidlá slovenského pravopisu*.

## Czech Republic
- Subtotals. Decree 500/2002 Sb. lists items but states no sums. That a parent
  equals its children, and the `*` result lines, are only inferred from the
  designations. Declare the sums you rely on in `relations`.
- DIČ assigned by the tax office, and the birth-number form used by individuals.
- IČO algorithm from a statute (the source used is a Ministry of Finance system
  document).
- A new accounting act is in parliament; decree 500/2002 may be replaced from
  2028 or later. Re-check the sources.

## Poland
- NIP and REGON check digits, and whether a KRS number has one.
- Balance sheet roll-ups: annex 1 prints no formulas for them.
- The balance relation reads "zobowiązania" (art. 3 ust. 1 pkt 29) as passive
  item B. Confirm with an accountant.
- Cash flow statements, annex 6, banks and insurers.
- A dictionary source for the locative month names.

## Germany
- Statement sums. HGB §§ 266 and 275 state none; the E-Bilanz taxonomy does, for
  tax concepts, and its reuse terms were not checked.
- Check digits of USt-IdNr and W-IdNr; Steuernummer check digits per state.
- Inflected month names from an official source.

## Hungary
- A current consolidated text of Act C of 2000 (amendments after 2015).
- Sums of balance sheet "A".
- The adószám check digit when the calculation gives 10.

## Ukraine
- The text and validity of НП(С)БО 1 and 25.
- Check digits of ЄДРПОУ, РНОКПП and ІПН.
- The micro-form result row 2350: the form label and the control list disagree on
  the sign of row 2310.
- "Of which" rows (`>=` controls) and checks across forms 1 and 2.
- A written rule for amounts in brackets, so expense rows printed that way are
  reported as `unknown`.

## Not yet built
- Benchmark on PDF and scanned documents, and with the official form sums.
- Login for the review service.
- The document list checks every document again, so it slows down as they pile up.
- A correction that is not a number is accepted and reported as `unknown`.
- Review page: only Noto Sans is bundled, so PDFs with non-embedded CJK, Arabic or
  Hebrew fonts may miss glyphs. Highlights are untested when a page's crop box
  differs from its media box.
- `brutto - korekcia = netto` between the asset columns.
- Recognising a printed blank cell, so an empty row does not stay `unknown`.
- Matching a value to the row and column it was taken from, not only to the page.
- National account check digits inside IBANs.
- Negative amounts in brackets (reported as `unknown`).
- Dates with two-digit years or slashes.
