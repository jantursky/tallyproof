# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/), versions follow SemVer.

## [1.1.0] - 2027-01-01

### Added
- `tallyproof mcp`: an MCP server with the tools `verify_extraction` and
  `list_packs`, over standard input and output, with the extra `mcp`.
- `position` check: on a PDF, an amount named `<row>.<column>` has to sit in its
  row and under its column header. Evidence carries the boxes of the value, the
  row and the header.
- Optional `rows` and `columns` in the extraction.
- Ruled tables are read by their lines. The Slovak pack knows the column headers
  and table titles of its forms.
- In the sums of a Slovak form, a cell printed blank counts as zero.
- `tallyproof bench --suite layout`, with the extra `bench`.
- Czech invoices (`cz.invoice`): VAT rates by supply date, tax and totals,
  account number check digits, IBAN against the account.
- `tallyproof bench --suite invoice`.

### Changed
- A PDF without recognisable row numbers or column headers now gives `unknown`
  for such amounts, where 1.0.1 could give `pass`.

## [1.0.1] - 2026-12-31

### Added
- `tallyproof bench --scan light|heavy` gives the model page images instead of
  text: a ruled table with a column of note numbers, and for `heavy` a low
  resolution, a skewed and noisy page, a stamp and a signature over the amounts.
  `--images` keeps the images.
- A `/chat/completions` service receives the images with the prompt. A program
  named with `--command` gets their file paths in the prompt.
- Pillow is now a declared dependency. The wheel includes the DejaVu Sans font.

## [1.0.0] - 2026-12-31

### Added
- Core checks with `pass`, `fail` and `unknown` results and evidence.
- Country packs for Slovakia, the Czech Republic, Poland, Germany, Hungary and
  Ukraine.
- `tallyproof check` command, optional OCR.
- `tallyproof serve` command: HTTP API, review web page, append-only audit log
  and a Dockerfile.
- `tallyproof bench`: synthetic statements with planted errors, for the checks
  alone or for a model.
- A static demo of the review page, with its own invented seven row statement.
