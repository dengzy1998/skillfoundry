# Markdown Toc

## Goal
Create a navigable table of contents from the headings in supplied Markdown.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

The tool reads ATX headings with one to six hash marks and up to three leading spaces. It removes optional closing hash marks and skips backtick or tilde fenced code blocks. Setext headings are not included. Anchors lowercase titles, change whitespace to hyphens, and strip punctuation except hyphens and underscores. Repeated anchors receive numeric suffixes, with collisions checked in document order, including headings omitted by the depth limit.

## Procedure
1. Collect `markdown` and optional `max_depth` (default 3, from 1 through 6).
2. Pass one JSON object to `python3 tools/run.py` through standard input.
3. Return the table of contents and included heading records.

## Output
The declared output object: `toc` and `headings`. The table of contents uses `- [title](#anchor)` lines, indented two spaces for each level below the shallowest included heading, without a trailing newline. Heading records contain `level`, `title` and `anchor` in source order. Headings deeper than the limit are omitted from both outputs. No included headings produces an empty string and an empty list.

## Failure behaviour
If the input is not a JSON object, Markdown is missing or not a string, or the depth is not an integer from 1 through 6, the tool writes a JSON error object to standard error and exits with code 1. Report that error instead of inventing headings.
