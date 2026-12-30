---
title: Germany
description: The DE pack checks German numbers, dates, units and identifiers. It ships no statement sums, so you declare them yourself.
sidebar:
  order: 4
---

## Forms

There are none. HGB §§ 266 and 275 list the items without arithmetic. Declare the sums you need in [`relations`](/input-format).

## Identifiers

| Field type | What happens |
| --- | --- |
| `tax_id` | A valid IdNr (11 digits) is `pass`. Everything else is `unknown`, never `fail`, because a Steuernummer can have the same length. |
| `vat_id` (USt-IdNr) | `fail` unless it is `DE` and nine digits, otherwise `unknown`. |
| `company_id` | Always `unknown`. |
| `iban` | `pass` or `fail`. |

## Numbers, dates and units

Decimal comma, with dots or spaces between groups. German month names are read, including Jänner and Feber. Units are recognised after "Angaben", "Beträge", "Werte" or "Zahlen", or on a line of their own, such as "in TEUR", "in Mio. EUR" or "in Euro".

## Sources

- [HGB § 266](https://www.gesetze-im-internet.de/hgb/__266.html).
- IdNr check digit: [ELSTER, "Prüfung der Steuer- und Steueridentifikationsnummer"](https://download.elster.de/download/schnittstellen/Pruefung_der_Steuer_und_Steueridentifikatsnummer.pdf), 2026-11-16.
- USt-IdNr format: [Bundeszentralamt für Steuern](https://www.bzst.de/SharedDocs/Downloads/DE/Merkblaetter/ust_idnr_aufbau.pdf?__blob=publicationFile&v=8).
- Month names: Amtliches Regelwerk der deutschen Rechtschreibung, 2024, and Unicode CLDR 49.1. Numbers: CLDR 49.1.

## Left out

- Statement sums. The official E-Bilanz taxonomy defines calculations, but for tax filing concepts, and its reuse terms were not checked.
- Check digits of USt-IdNr and W-IdNr, and Steuernummer check digits per state.
- Inflected month names from an official source.
