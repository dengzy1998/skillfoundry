# Source Compare

## Goal
Given one claim and two or three source texts supplied by the user, produce a neutral comparison the user can trust at a glance.

## Inputs
A JSON object with `claim` and `sources` (array of {name, text}). All sources are provided as input; no network access is needed or permitted.

## Procedure
1. Extract from each source the sentences that bear on the claim.
2. List points all sources agree on, quoting the shared fact, not the wording.
3. List disagreements with each side attributed by source name.
4. Set confidence: high only if sources are independent and agree on the core fact; medium if they agree with caveats; low if they conflict or share one origin.
5. Flag when two sources appear to copy a third (identical unusual phrasing).

## Output
Emit exactly the declared output object. Do not add your own verdict on the claim itself.

## Failure behaviour
If fewer than two sources are provided, return empty lists and confidence `low`, with the disagreement entry `only one source provided`.
