# Color Contrast

## Goal
Check the WCAG 2.x contrast of foreground text against its background.

## Procedure
1. Collect `foreground` and `background` as three- or six-digit hex colors, with an optional leading hash.
2. Pass one JSON object to `tools/run.py` on standard input.
3. Return the tool's JSON output unchanged. The tool linearises sRGB channels and computes relative luminance using weights 0.2126, 0.7152, and 0.0722.
4. Interpret the flags using the unrounded contrast: AA normal 4.5, AA large 3.0, AAA normal 7.0, AAA large 4.5. The displayed ratio is rounded to two decimals.

## Output
Emit `ratio`, `aa_normal`, `aa_large`, `aaa_normal`, and `aaa_large` in the declared object. Large text means at least 18 point regular or 14 point bold.

## Failure behaviour
Invalid JSON, missing fields, wrong field types, or unparseable colors produce an error object on standard error and exit code 1. Report the error and request valid colors rather than inventing a result.
