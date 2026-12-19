---
name: writing-guidelines
description: Review docs/prose for Writing Guidelines compliance. Use when asked to "review my docs", "check writing style", "audit prose", "review docs voice and tone", or "check this page against the writing handbook".
metadata:
  author: vercel
  version: "1.0.0"
  argument-hint: <file-or-pattern>
---

# Writing Guidelines

Review files for compliance with Writing Guidelines.

## How It Works

1. Read the bundled guidelines at [references/command.md](references/command.md)
2. Read the specified files (or prompt user for files/pattern)
3. Check against all rules in the guidelines
4. Output findings in the terse `file:line` format

## Guidelines Source

The rules are bundled with this skill in [references/command.md](references/command.md). Read that file before each review. Do not fetch rules from the network.

Local change: upstream's version of this skill fetches the rules from the `main` branch on every run. This copy uses a snapshot pinned to a reviewed commit, the same way Vercel's `web-design-guidelines` skill does:

Source: https://github.com/vercel-labs/writing-guidelines/blob/83e2316b034cf572400513538e4e4da01c4cc742/command.md

SHA-256: `d280e210755f69e8b0c5597f19d236382125570615daa67197359dc7d8b537a8`

The file contains all the rules and output format instructions.
Where it says `$ARGUMENTS`, use the files or pattern the user asked to review.

## Rules that only apply to Vercel's docs

The rules were written for vercel.com/docs. When reviewing TechLearn content, skip the rules about these items and apply the rest:

- `meta.*` front matter (`contentType`, `title`, `navLabel`, `category`)
- the `<Steps/>` component
- Vercel dashboard, docs and AI Gateway links
- the ACME demo account
- model strings in examples
- Vercel's PR and review process

## Updating the Guidelines

To update the snapshot to a newer upstream version:

1. Get the latest commit SHA: `gh api repos/vercel-labs/writing-guidelines/commits/main --jq .sha`
2. Download it: `curl -fsSL https://raw.githubusercontent.com/vercel-labs/writing-guidelines/<SHA>/command.md -o references/command.md`
3. Review the changes, then update the Source URL and SHA-256 above (`sha256sum references/command.md`)

## Usage

When a user provides a file or pattern argument:
1. Read [references/command.md](references/command.md)
2. Read the specified files
3. Apply all rules from the guidelines
4. Output findings using the format specified in the guidelines

If no files specified, ask the user which files to review.
