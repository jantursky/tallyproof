// Writes docs/changelog.md from the CHANGELOG.md at the repository root.
import { readFileSync, writeFileSync } from "node:fs";

const source = new URL("../../../CHANGELOG.md", import.meta.url);
const target = new URL("../docs/changelog.md", import.meta.url);

// The page gets its title from the frontmatter, so the top heading is dropped.
const body = readFileSync(source, "utf8").replace(/^# .*\n+/, "");

writeFileSync(
  target,
  `---
title: Changelog
description: Notable changes to Tallyproof, taken from CHANGELOG.md in the repository.
sidebar:
  order: 8
---

${body}`,
);
