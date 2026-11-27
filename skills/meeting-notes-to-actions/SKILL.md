# Meeting Notes to Actions

## Goal
Pull the commitments out of meeting notes so nothing agreed in the room gets lost.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the raw notes text as input.
2. Run the tool: lines containing TODO or starting with an @mention become actions, with the owner taken from the mention when present.
3. Review the returned actions with the participants before saving them anywhere.

## Output
The declared output object: `actions`, each with `task` and optional `owner`.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
