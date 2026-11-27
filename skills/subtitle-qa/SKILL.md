# Subtitle QA

## Goal
Check finished subtitle cues for the two defects viewers notice most: overlaps and unreadably long lines. This skill checks cues; it does not create or convert subtitles.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass cues as {start, end (seconds), text} records.
2. Run the tool.
3. Fix flagged cues in your editor and re-run until the issue list is empty.

## Output
The declared output object: cue count and `issues` (cue index + problem: overlap or line too long).

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
