# JSON Schema Drafter

## Goal
Given one or more example JSON values, draft the JSON Schema that describes them — tight enough to catch errors, loose enough not to reject valid data.

## Inputs
A JSON object with `examples` (array of JSON values) and optional `root_name`.

## Procedure
1. Infer primitive types from values; integers stay integer unless a float appears.
2. A property is required only if present in every example object.
3. For strings that look like dates, emails or URIs in every example, add the matching `format`.
4. Merge array item schemas across examples; use enum only when a field takes the same 2-4 short string values everywhere.
5. Never invent constraints (minLength, patterns) the examples do not demonstrate.

## Output
Emit exactly the declared output object with the draft under `schema`. Use draft-07 keywords only.

## Failure behaviour
If examples disagree on the root type, describe the majority type and note the conflict by adding a `description` at the root.
