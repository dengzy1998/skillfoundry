# Release Checklist

## Goal
Given a summary of what changed and what was tested, decide whether a release is ready and name exactly what still blocks it.

## Inputs
A JSON object with `changes` (array of strings), `tests_run` (array of strings), and `breaking` (bool, whether the change breaks compatibility).

## Procedure
1. A release is blocked if: tests_run is empty, a breaking change has no migration note in changes, or any change mentions secrets, payments or data deletion without a matching test entry.
2. List each blocker as one sentence naming the missing evidence.
3. List remaining checks (changelog updated, version bumped, rollback path known) only when the input does not already cover them.
4. ready is true only when blockers is empty.
5. Do not soften a blocker into a check.

## Output
Emit exactly the declared output object: `ready`, `blockers`, `checks`.

## Failure behaviour
If `changes` is empty, ready is false with the single blocker `no change summary provided`.
