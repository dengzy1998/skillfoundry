# ISBN Check

## Goal
Check the format and checksum of a supplied book number without looking up bibliographic data.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

The tool removes whitespace and hyphens. ISBN-10 uses nine digits followed by a digit or uppercase `X`, with weights from 10 down to 1 and a sum divisible by 11. ISBN-13 uses thirteen digits, requires prefix 978 or 979, and checks the alternating 1 and 3 weighted sum modulo 10. The tool checks structure and arithmetic only, without checking whether a number has been assigned to a book.

## Procedure
1. Collect `isbn` as a string, preserving check-letter case.
2. Pass one JSON object to `python3 tools/run.py` through standard input.
3. Return validity, detected format and the normalized value.

## Output
The declared output object: `valid`, `format` and `normalized`. A recognized numeric structure retains its format even when its checksum fails; a thirteen-digit number with another prefix is reported as ISBN-13 but is invalid. Wrong lengths or character positions return an empty format. The normalized value retains the stripped string only when every character is a digit or uppercase `X`; otherwise it is empty. Empty input returns false and two empty strings.

## Failure behaviour
If the input is not a JSON object, the book number is missing or not a string, or JSON parsing fails, the tool writes a JSON error object to standard error and exits with code 1. A malformed book-number string is a successful check with `valid` false, not a tool failure. Report the tool result unchanged.
