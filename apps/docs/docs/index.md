---
title: Tallyproof
description: Deterministic checks for data that a model extracted from financial statements. Each check answers pass, fail or unknown, with a reason.
sidebar:
  label: Overview
  order: 0
---

Tallyproof checks data that an LLM extracted from financial statements. It does not trust the model. Every check is deterministic and answers `pass`, `fail` or `unknown`, with a reason and, where there is one, the place in the document. `unknown` is never turned into `pass`.

It runs offline and calls no model. You bring the extraction as JSON and, ideally, the PDF it came from. In the GitHub repository it is listed as "Document Check: Tallyproof".

[Try the review page in your browser](https://tallyproof-delta.vercel.app): a demo with invented data.

## What it checks

- The value is printed in the document, on the stated page.
- The printed text, read with the country's number and date rules, equals the value.
- Identifiers follow a confirmed format or check-digit rule.
- Words do not mix Latin and Cyrillic letters.
- Subtotals and identities add up.
- The stated unit (units, thousands, millions) matches.
- The two reporting periods are in order.

Country packs exist for [Slovakia](/country-packs/slovakia), the [Czech Republic](/country-packs/czech-republic), [Poland](/country-packs/poland), [Germany](/country-packs/germany), [Hungary](/country-packs/hungary) and [Ukraine](/country-packs/ukraine).

A pass is not proof that a value is right. Read the [limitations](/limitations) before you rely on a result.

## Where to go next

- [Getting started](/getting-started): run the bundled example.
- [Input format](/input-format): the JSON you pass in.
- [Checks and verdicts](/checks-and-verdicts): what each result means.
- [Review service](/review-service): a local HTTP API for people who confirm or correct values.

Tallyproof is released under the MIT license. It is not accounting, audit or legal advice.
