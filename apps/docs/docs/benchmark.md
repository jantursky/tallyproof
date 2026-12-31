---
title: Benchmark
description: Measure what the checks catch on synthetic statements with planted errors, alone or for a model.
sidebar:
  order: 7
---

`tallyproof bench` makes small synthetic statements for the six countries,
plants one error in each and counts what the checks do with it. It needs no
model and no network.

```bash
tallyproof bench --documents 10
```

With the errors simulated, 10 documents per country and error gave these results
(version 1.0.0). "Caught" means the wrong value was reported as `fail` or sent to
review as `unknown`.

| Planted error | Caught |
|---|---|
| a digit changed or swapped, sign flipped, value multiplied by 1000 | all |
| value taken from the other year | all |
| wrong date, lost diacritics, wrong unit, changed identifier or IBAN | all |
| subtotal, profit or IBAN printed wrong in the document | all |
| identifier printed wrong in the document | 56 of 60 |
| two rows of one sum swapped | none |
| current and previous year swapped as a whole | none |

The last two rows are blind spots: the sums still hold and every value is printed
on the page. No check ties a value to the row and column it came from. The four
missed identifiers are Hungarian tax numbers with a changed digit outside the
part that has a check digit. Clean documents raised no false alarm. When one
value in a sum is wrong, the other values of that sum fail with it, so a
reviewer sees more fields than the wrong one.

To measure a model, give it the same documents. The errors counted are then its
own, plus the ones printed wrong in the document:

```bash
TALLYPROOF_API_KEY=... tallyproof bench --base-url https://host/v1 --model name
tallyproof bench --command "name=./ask-model.sh"   # prompt on stdin, answer on stdout
```

Both send the synthetic documents to the service you name, and a hosted model
may charge for it. Without `--scan` the documents are plain text. PDF reading and
OCR are not measured, and the sums are declared by the benchmark, not taken from
the official forms. Treat the numbers as a regression measure, not as accuracy on real
statements.

The model can also get page images instead of text. Each statement is then drawn
as a ruled table with a column of note numbers. `light` is a clean page. `heavy`
is a small, skewed and noisy JPEG with a stamp and a signature over some of the
amounts.

```bash
tallyproof bench --scan heavy --images pages --command "name=./ask-model.sh"
```

A `/chat/completions` service receives the images with the prompt. A program
named with `--command` gets their file paths and has to open them itself. The
checks still compare with the exact text of the page, so this measures how well
the model reads and what the checks catch after that. It does not measure OCR.

On 2026-12-31 two models read the same documents, 3 per country, 90 documents
each:

| Model | Fields extracted right | Printed errors reported `fail` | sent to review | missed | False alarms |
|---|---|---|---|---|---|
| claude-haiku-5-5 | 1980 of 1980 | 58 of 72 | 12 | 2 | 0 |
| claude-sonnet-5-6 | 1980 of 1980 | 58 of 72 | 12 | 2 | 0 |

Neither model made an extraction error, so these documents do not tell the two
apart, and the run says nothing about how often a model is wrong on a real
statement. The 72 errors are the ones printed wrong in the documents. Both
missed ones are Hungarian tax numbers. 48 correct values came back `unknown`.

The same two models then read the statements as `--scan heavy` page images, again
3 per country. A reading error is a value the model got wrong. The 72 errors
printed in the documents come on top.

| Model | Reading errors | All errors | reported `fail` | sent to review | missed | False alarms | Right values that fail with a wrong one |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 101 | 173 | 159 | 12 | 2 | 1 | 136 |
| claude-sonnet-5-6 | 29 | 101 | 87 | 12 | 2 | 0 | 0 |

The pages hold 2160 values. For each model the checks reported all errors but two as `fail` or
`unknown`, and the two they missed are again Hungarian tax numbers. This relies
on the benchmark's own sums, which cover the amounts. On a real statement, a
misread value outside every sum can still pass if the same text is found
elsewhere on the page. `light` was not measured.

