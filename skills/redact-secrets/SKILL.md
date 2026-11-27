# Redact Secrets

## Goal
Reduce accidental exposure by replacing common sensitive patterns in supplied text.

## Procedure
1. Accept one JSON object containing the text to inspect.
2. Run `tools/run.py` with that object on standard input.
3. The tool checks authorization values, contact addresses, long hexadecimal strings, and long digit sequences in that order.
4. Return the tool's output object unchanged and do not infer values that were not matched.

## Output
Emit `redacted`, `findings`, and `total`. Each finding names a category and gives its replacement count; findings are ordered by category.

## Failure behaviour
Invalid JSON, a missing text field, or a text value of the wrong type produces an error object on standard error and exit code 1. Report the error and request a valid text value.
