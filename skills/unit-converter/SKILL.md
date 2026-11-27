# Unit Converter

## Goal
Convert a measurement without rounding surprises or unit mix-ups.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass value, from_unit and to_unit (supported: mm, cm, m, km, in, ft, mi; g, kg, lb, oz; C, F, K).
2. Run the tool.
3. Report the converted value with its unit; keep at most 6 significant decimals.

## Output
The declared output object: converted `value` and target `unit`. Unknown units exit non-zero.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
