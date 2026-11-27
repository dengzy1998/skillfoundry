# JSON Diff Summary

## Goal
Identify structural changes between two JSON values without expanding whole added or removed subtrees.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

Objects are compared by key and arrays by index. Paths start at `$`, append `.key` for an object member, and append `[index]` for an array element. Keys are appended literally, without escaping. A member present on only one side contributes its subtree root path to `added` or `removed`. A changed scalar or a change of JSON type contributes one `changed` record. Booleans are distinct from numbers; equal integer and decimal representations of a number compare equal.

## Procedure
1. Collect `before` and `after`; either may be any JSON value, including null.
2. Pass one JSON object to `python3 tools/run.py` through standard input.
3. Return the path lists, change records and counts.

## Output
The declared output object: `added`, `removed`, `changed` and `summary`. All three lists are sorted lexicographically by path. Change records contain `path`, `old` and `new`; the summary counts records in each list. Identical inputs produce empty lists and zero counts.

## Failure behaviour
If the input is not a JSON object, either required member is missing, or the input cannot be parsed as JSON, the tool writes a JSON error object to standard error and exits with code 1. Excessively deep input also fails with an error object. Report the error instead of inventing a diff.
