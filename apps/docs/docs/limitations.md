---
title: Limitations
description: What Tallyproof cannot tell you, which documents and rules are not covered, and similar open-source projects.
sidebar:
  order: 7
---

## What a result does not tell you

- A pass is not proof that a value is right. `position` ties an amount to its row and column only on a PDF, and only for names such as `<row>.<column>`. Other values are only searched for on the page.
- `position` reads headers in words only for the Slovak forms. Elsewhere they need `columns`, and a header split over two lines is read only where the table is ruled. It is `unknown` when a row number appears twice.
- When a sign, bracket or currency symbol makes a printed number unclear, the answer is `unknown`.
- Hidden text is only partly detected. White, tiny and off-page text is ignored, but text drawn in invisible render mode or covered by a shape is not noticed.
- Sums are compared exactly unless you set `tolerance`. Statements rounded to whole units may need one.
- Identifiers without an official rule stay `unknown`. Existence is never checked.
- The audit log of the [review service](/review-service) is not signed.

## What is not covered

- Only the [listed forms](/country-packs). Abbreviated and consolidated statements, cash flow and changes in equity are not.
- Czech subtotals and German sums are not built in, because no official text used by the project states them.
- Hungarian forms follow the 2015 text of the annexes. Later amendments were not checked.
- A blank cell counts as zero only in the sums of a form that names its tables (the Slovak ones), on a ruled PDF. Otherwise a row you do not extract makes its sum `unknown`.
- `brutto - korekcia = netto` between asset columns is not checked.
- Dates with two-digit years or slashes are not read.
- National account check digits inside IBANs are not checked.
- Layout handling is simple. Rotated pages, multi-column text and merged cells may not be read correctly.

This is not accounting, audit or legal advice. The reasons behind each gap are listed in [TODO.md](https://github.com/jantursky/tallyproof/blob/main/TODO.md).

## Similar projects

One of these may suit you better.

- [fieldproof](https://github.com/antonsoo/fieldproof) links extracted fields to the words they came from, with a review interface.
- [groundgate](https://github.com/mohanraj00/groundgate) admits, flags or rejects extracted facts and keeps receipts.
- [python-stdnum](https://github.com/arthurdejong/python-stdnum) validates many national identifiers. Tallyproof uses it (LGPL-2.1-or-later).
