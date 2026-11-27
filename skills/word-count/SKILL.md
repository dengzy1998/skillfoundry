# Word Count

## Goal
Count a text the same way every time: whitespace-separated words, newline-separated lines.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the text.
2. Run the tool.
3. Report all three numbers together so the user can compare drafts fairly.

## Output
The declared output object: `words`, `lines`, `characters`. Empty text counts as zero of each.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
