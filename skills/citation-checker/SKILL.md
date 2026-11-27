# Citation Checker

## Goal
Validate a list of citation records before they go into a paper or report.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Collect the citations as the declared input object.
2. Run `tools/run.py` with the input on stdin.
3. Return the tool output: how many were checked and one issue entry per problem found.

## Output
The declared output object: `checked` count and `issues` (index + problem).

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
