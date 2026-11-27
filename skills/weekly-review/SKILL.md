# Weekly Review

## Goal
Turn the user's raw week notes (done, half-done, abandoned, surprising) into an honest weekly review they can act on in five minutes.

## Inputs
A JSON object with `notes` (free text) and optional `last_week_promises` (array of strings).

## Procedure
1. Extract completed outcomes as wins — outcomes, not activities ('shipped X', not 'worked on X').
2. Extract misses: promised-but-undone and abandoned items, stated plainly without excuses.
3. If `last_week_promises` is given, account for every promise in wins or misses.
4. Build next_week from unfinished business plus at most one new item; cap the list at five.
5. Never invent numbers, dates or results the notes do not contain.

## Output
Emit exactly the declared output object: `wins`, `misses`, `next_week`.

## Failure behaviour
If notes are empty, return three empty arrays rather than fabricating a week.
