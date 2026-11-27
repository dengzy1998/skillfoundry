# Changelog Writer

## Goal
Turn structured commit records into a readable changelog section.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Collect commits as {type, scope?, message} records.
2. Run the tool.
3. Present the returned Markdown under the release heading of your changelog.

## Output
The declared output object with a single `markdown` string.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
