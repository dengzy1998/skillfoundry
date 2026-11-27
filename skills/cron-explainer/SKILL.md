# Cron Explainer

## Goal
Translate a cron expression into a sentence a human can sanity-check before it fires at 3 a.m.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the five-field expression.
2. Run the tool.
3. Read the explanation back to the user verbatim; if it does not match their intent, the expression is wrong, not the explanation.

## Output
The declared output object with one `explanation` string. Lists, ranges and steps are described; weekday names are used for 0-6.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
