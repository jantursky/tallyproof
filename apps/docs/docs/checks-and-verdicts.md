---
title: Checks and verdicts
description: The meaning of pass, fail and unknown, every check Tallyproof runs, its reason codes, and how a document gets its overall status.
sidebar:
  order: 3
---

## Verdicts

| Status | Meaning |
| --- | --- |
| `pass` | The check could be decided and the value satisfies it. |
| `fail` | The check could be decided and the value does not satisfy it. |
| `unknown` | The check could not be decided. It is never turned into `pass`. |

A field's status combines the results that name it. The document status combines all results and field statuses. Any `fail` wins, then any `unknown`. If nothing was checked, the status is `unknown`.

## The report

`verify()` returns a `Report` with `status`, `unit`, `fields` and `results`. Each result has:

- `check`: the name of the check.
- `status`: `pass`, `fail` or `unknown`.
- `reason`: a stable, machine-readable code.
- `message`: a sentence for people.
- `fields`: names of the fields involved.
- `evidence`: page, printed text, and, when known, the box on the page and character offsets.

## Checks

### source

The value is printed in the document, on the stated page. Text that is white, tiny or off the page is ignored.

| Reason | Status | When |
| --- | --- | --- |
| `found` | pass | The value is printed. |
| `wrong_page` | fail | It is only on another page than the stated one. |
| `not_found` | fail | It is nowhere, and every page could be read reliably. |
| `diacritics_differ`, `script_differs` | fail or unknown | A text value matches only after removing diacritics, or after treating look-alike Latin and Cyrillic letters as equal. `unknown` when the pages are not reliable. |
| `no_document` | unknown | No document was given. |
| `page_unclear`, `unreadable_pages` | unknown | Some page cannot be read with certainty, for example a scan. |
| `number_ambiguous`, `date_format`, `partial_match` | unknown | Something printed may or may not be this value. |

### position

An amount named `<row>.<column>` is printed in its row and column. It runs on documents read from a PDF, not on plain text.

The row is found by the number printed on it, taken from the end of the row name (`bs.001` is `001`), or by the number or label given in `rows`. The column is found by the header above it: the year or date of `period`, or the text given in `columns`. The order of the columns is never used.

| Reason | Status | When |
| --- | --- | --- |
| `in_place` | pass | The value is in the expected row and column. |
| `other_row`, `other_column` | fail | Every place it is printed is clearly another row or column. |
| `row_not_named` | unknown | The row name has no number and `rows` does not name it. |
| `row_not_found`, `row_repeated` | unknown | The row is not on the page, or more than one answers to it. |
| `not_located` | unknown | The value was not found in a table. |
| `layout_unclear` | unknown | Its row or column cannot be determined, for example without a header. |

Where the table is ruled, the drawn lines decide the row and the cell of a value, and a pack may know headers in words. The Slovak pack knows those of its two forms, including gross and correction (columns `gross` and `correction`).

The evidence has up to three boxes, marked by `role`: `value`, `row` and `header`. A page without headers continues the one before it only if its columns line up. On OCR pages the check never fails.

`verify(..., position=False)` turns the check off.

### format

The printed `text`, read with the country's number and date rules, equals `value`. It runs for amounts that have `text` and for every date.

| Reason | Status | When |
| --- | --- | --- |
| `text_matches` | pass | Both read the same. |
| `text_differs` | fail | They differ. |
| `not_canonical` | fail | `value` is not in canonical form. |
| `no_printed_text` | unknown | A date came without `text`. |
| `number_format`, `number_ambiguous`, `date_format`, `month_unknown`, `date_impossible` | unknown | The printed text cannot be read with certainty. |

### identifier

A confirmed format or check-digit rule of the country holds, for `company_id`, `tax_id`, `vat_id` and `iban`. Existence is not looked up anywhere.

| Reason | Status | When |
| --- | --- | --- |
| `checksum_ok` | pass | The check digit is right. |
| `checksum_failed` | fail | The check digit is wrong. |
| `format` | fail | The value does not have the confirmed format. |
| `rule_unverified` | unknown | No official publication confirms the rule. |
| `no_rule` | unknown | The pack has no rule for this kind of value. |

### script

Applies to `text` fields. It reports `mixed_script` (fail) when one word mixes Latin and Cyrillic letters. It produces no result otherwise.

### sum

A subtotal or identity from the form, or from your `relations`, holds within `tolerance`.

In a sum of a form, an amount you did not extract counts as zero when its cell is printed blank. That needs a PDF, a ruled table under the title the form names, exactly one matching row, and a cell with no text, curve or image. Your own `relations` never use it.

| Reason | Status | When |
| --- | --- | --- |
| `sum_ok` | pass | It adds up. |
| `sum_differs` | fail | It does not. The message shows both numbers. |
| `rows_missing` | unknown | A row needed by the sum was not extracted. |
| `column_missing` | unknown | There is a previous period but no previous amounts. |
| `not_canonical`, `too_long` | unknown | An amount could not be read. |

### exclusive

Some forms print two rows of which at most one holds an amount, such as profit and loss. The check fails with `exclusive_rows` when both hold one and with `negative_row` when such a row has a minus sign. It passes with `exclusive_ok`. Only the Ukrainian full income statement defines such pairs at present.

### form

This result appears only when the sums of a form could not be applied, always with status `unknown`: `no_relations` (amounts came with neither a form nor relations), `form_not_verified` (the pack has no such form) or `form_validity` (no period, or the period ends outside the form's validity).

### unit

Compares the declared `unit` with what the document states. It runs when there is at least one amount.

| Reason | Status | When |
| --- | --- | --- |
| `unit_ok` | pass | The document states one unit and it matches. |
| `unit_differs` | fail | The document states another unit. |
| `unit_not_stated` | unknown | No unit phrase was found. |
| `unit_conflict` | unknown | The document states several units. |

### period

The dates of the two periods are ordered. A wrong order fails with `period_order`. A correct order passes with `period_order_ok`. `no_previous_period` and `period_gap` are `unknown`. When the order is right, each period date is also looked up in the document with the `source` check.
