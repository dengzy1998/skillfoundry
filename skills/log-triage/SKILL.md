# Log Triage

## Goal
Get from a wall of log text to the three errors that matter, in seconds.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the log excerpt as text.
2. Run the tool.
3. Investigate the top error lines first; report counts before quoting raw lines.

## Output
The declared output object: `errors`, `warnings`, and up to three `top_errors` by frequency.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
