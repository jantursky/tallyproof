---
title: MCP server
description: Run Tallyproof as a local MCP server, set it up in Claude Code, and see which files it can read and what its two tools return.
sidebar:
  order: 6
---

`tallyproof mcp` offers the checks as [MCP](https://modelcontextprotocol.io) tools over standard input and output. It opens no port and makes no network connection. It needs version 1.1.0 or later and the extra `mcp`.

## Set up in Claude Code

```bash
git clone https://github.com/jantursky/tallyproof
claude mcp add tallyproof -- uv run --directory /path/to/tallyproof --extra mcp tallyproof mcp --root /path/to/statements
```

Use absolute paths. `--root` names a folder whose PDF files the server may read, and can be repeated. Check the connection with `claude mcp get tallyproof`, then ask, for example:

> Extract the balance sheet from statement.pdf and verify it with tallyproof. Show me everything that did not pass.

Remove it with `claude mcp remove tallyproof`.

## What leaves your machine

The server itself sends nothing. Claude Code does: the tool's answers, which quote text from the PDF, go to the model you use, and so does a document you ask it to read. Do not use it with documents that must not reach that model.

## Files it can read

- Only files ending in `.pdf` under a `--root` folder, up to 20 MB.
- Paths are resolved before they are tested, so `..` and symbolic links cannot lead outside.
- Without `--root` it reads no file. Extractions can still be checked, and nothing about the source passes.
- Every refused path gets the same answer.

## Tools

### verify_extraction

| Argument | Meaning |
| --- | --- |
| `extraction` | The [extraction](/input-format), as an object. |
| `pdf_path` | Optional. Absolute, or relative to a root. |
| `ocr_language` | Optional Tesseract code such as `slk`. Needs the `ocr` extra. |
| `include_passed` | Also return passed checks. Default `false`. |
| `limit` | Most results and fields to return, 1 to 1000. Default `100`. |

It returns `status`, `unit`, the counts of passed, failed and unknown `checks` and `fields`, the `results` and `problem_fields` with fails first, and `left_out`, the number dropped by `limit`. An input or file it cannot use is a tool error, never a verdict.

### list_packs

The installed countries, their built-in forms with source and validity, and the field types.

Text quoted as evidence comes from the document. A document can contain text written to steer a model, so treat it as data.
