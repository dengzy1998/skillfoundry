# CSV Profiler

## Goal
Get the shape of a CSV file before doing anything else with it.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the CSV content as text.
2. Run the tool.
3. Report rows, columns and where the holes are before proposing any analysis.

## Output
The declared output object: `rows` (excluding header), `columns`, `null_counts` per column.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
