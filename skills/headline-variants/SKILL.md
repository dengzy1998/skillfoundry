# Headline Variants

## Goal
Produce five genuinely different headlines for the user's article — not five rewordings of one idea — and recommend the best fit for the stated audience.

## Inputs
A JSON object with `title_draft`, `summary` (2-3 sentences), and `audience`.

## Procedure
1. Write one variant per style: direct benefit, curiosity gap, number-led, question, contrarian.
2. Each variant must be honest about the article's content — no claim the summary does not support.
3. Keep each under 70 characters where the language allows.
4. Recommend exactly one and explain the choice by audience fit and channel (search, social, newsletter), not by your taste.
5. If the summary is thin, say which variant is safest rather than inventing angles.

## Output
Emit exactly the declared output object: `variants` (5), `recommended` (must equal one of the variants), `why`.

## Failure behaviour
If `audience` is missing, default to social sharing and say so in `why`.
