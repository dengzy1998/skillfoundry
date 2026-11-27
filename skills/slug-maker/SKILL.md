# Slug Maker

## Goal
Convert a title or phrase into a compact slug suitable for content names.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

The tool lowercases text, applies Unicode NFKD normalization and removes combining accents. It keeps Unicode letters and digits, replaces each run of other characters with the selected separator, and trims separators from both ends. If a length limit cuts a word, the tool uses the last separator boundary that fits, or a hard cut if there is no boundary. A complete word ending exactly at the limit is retained.

## Procedure
1. Collect `text`, optional `separator` (`-` by default, or `_`), and optional positive integer `max_length`.
2. Pass one JSON object to `python3 tools/run.py` through standard input.
3. Return the resulting slug, including an empty string when the input has no usable characters.

## Output
The declared output object with a single `slug` string.

## Failure behaviour
If the input is not a JSON object, text is missing or not a string, the separator is unsupported, or the length limit is not a positive integer, the tool writes a JSON error object to standard error and exits with code 1. Report that error instead of choosing replacement values.
