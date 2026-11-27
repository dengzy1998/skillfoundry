# Dedupe Records

## Goal
Clean a record list that accumulated duplicates from merges or repeated imports.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the records and the key that identifies a record.
2. Run the tool; first occurrence wins, order is preserved.
3. Report how many were removed before using the cleaned list.

## Output
The declared output object: cleaned `records` and the `removed` count.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
