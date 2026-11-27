# Todo Scanner

## Goal
Collect task markers from supplied text so the user can review outstanding work by line.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

The tool scans each line for a case-sensitive marker at word boundaries. The default markers are `TODO`, `FIXME`, `HACK` and `XXX`. Each matching line produces one item for its earliest marker; ties follow the supplied marker order. The remaining text is trimmed and one optional leading colon is removed. Empty marker strings are ignored, and an empty marker list produces no matches.

## Procedure
1. Collect `text` and, if needed, a custom `markers` list.
2. Pass one JSON object to `python3 tools/run.py` through standard input.
3. Report the count and matched lines in source order.

## Output
The declared output object: `count` and `items`. Each item contains a 1-based `line`, the matched `marker`, and the trimmed remainder as `text`. Empty text returns count 0 and an empty list.

## Failure behaviour
If the input is not a JSON object, text is missing or not a string, or markers is not an array of strings, the tool writes a JSON error object to standard error and exits with code 1. Report that error instead of inventing matches.
