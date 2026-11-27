# Standup Notes

## Goal
Turn rough daily notes into a clear update that teammates can scan quickly.

## Procedure
1. Read the notes and optional date as supplied.
2. Sort past-tense completed work into `yesterday` and planned work into `today`.
3. Put anything waiting on another person, team, or outside dependency into `blockers`.
4. Split compound sentences into separate items while keeping the person's own wording where possible.
5. Leave a section empty when the notes provide no item for it.

## Output
Return exactly the declared object with `yesterday`, `today`, and `blockers` as arrays of concise strings.

## Failure behaviour
If the notes are missing or too unclear to classify, ask for clarification. Do not turn uncertain work into a completed task or invent a blocker.
