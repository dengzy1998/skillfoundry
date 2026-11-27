# Thread Splitter

## Goal
Turn a long draft into a readable numbered thread instead of one truncated post.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

## Procedure
1. Pass the full draft text as input.
2. Run the tool; it packs words into posts of at most 270 characters and appends numbering like (1/4).
3. Post the returned sequence in order; do not edit inside a post without re-running the tool.

## Output
The declared output object: `posts` in order and their `count`.

## Failure behaviour
If the input does not match the declared schema, the tool exits non-zero with an error object; the agent must report that error instead of guessing a result.
