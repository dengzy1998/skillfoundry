# Flashcard Maker

## Goal
Convert a study passage into focused cards that can be reviewed independently.

## Procedure
1. Read the passage and optional requested count.
2. Identify discrete facts, definitions, relationships, and processes supported by the text.
3. Make one fact per card. Use a direct question or a cloze prompt on the front.
4. Put the shortest complete answer on the back; do not make a card depend on another card.
5. Use the requested count when it is practical, prioritizing the most central facts.
6. Summarize the source in one sentence without adding outside facts.

## Output
Return exactly the declared object with `cards` containing `front` and `back` strings, plus `source_summary`.

## Failure behaviour
If the text is missing or does not contain a usable fact, ask for a clearer passage. Do not invent facts or pad the deck with unsupported answers.
