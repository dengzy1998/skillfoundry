# PR Summary

## Goal
Give a reviewer the shape of a pull request in one glance: size, balance and risk.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Collect per-file additions and deletions.
2. Run the tool.
3. Lead your review comment with the returned summary line, then the risk rating and why.

## Output
The declared output object: totals, `risk` (high if any file changed more than 300 lines or deletions exceed twice the additions; medium above 100 total lines), and a one-line `summary`.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
