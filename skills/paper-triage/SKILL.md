# Paper Triage

## Goal
Help the user decide in under a minute whether a paper deserves a full read, a skim, or a skip, based only on its title and abstract.

## Inputs
A JSON object with `title`, `abstract`, and `user_focus` (what the user is currently working on). Optionally verify bibliographic metadata through the Crossref API (api.crossref.org) when a DOI is present.

## Procedure
1. Read the abstract once for the claim, once for the method.
2. Score relevance to `user_focus` (0-4), method soundness signals (0-3), and novelty signals (0-3).
3. Map the total: 8-10 read, 5-7 skim, 0-4 skip.
4. Write 2-4 reasons, each tied to a specific phrase in the abstract — never generic praise.
5. If a DOI is given, you may confirm title and year via Crossref before scoring.

## Output
Emit exactly the declared output object: `decision`, `score`, `reasons`. No extra prose outside the JSON.

## Failure behaviour
If the abstract is missing or under 40 words, return decision `skip`, score 1, and the single reason `abstract too short to judge`. Never invent results the abstract does not state.
