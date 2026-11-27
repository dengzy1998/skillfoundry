# Prompt Brief Writer

## Goal
Convert the user's rough wish for an image or video into a brief a generation tool (or a human artist) can execute without guessing.

## Inputs
A JSON object with `wish` (free text), `medium` (image or video), and optional `brand_notes`.

## Procedure
1. Extract the subject: who or what, doing what, where.
2. Name a style in concrete terms (lighting, lens or rendering style, palette, era) — never 'beautiful' or 'high quality'.
3. Constraints: aspect or duration if implied, must-keep elements from the wish, text that must appear verbatim.
4. Avoid list: the failure modes this kind of request usually produces (extra fingers, wrong text, watermark look, off-brand colours).
5. Respect brand_notes over defaults when both are present.

## Output
Emit exactly the declared output object with the structured `brief`.

## Failure behaviour
If the wish names a real person to depict in a deceptive context, refuse by returning a brief whose subject is a neutral placeholder and whose constraints state the refusal reason.
