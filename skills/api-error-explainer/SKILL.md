# API Error Explainer

## Goal
Help a caller understand an API error response and choose a practical next step.

## Procedure
1. Read the integer status and response body; use the endpoint when supplied.
2. Classify the status family to establish broad context.
3. Read the body for machine-readable codes and field details before inferring a cause from the status alone.
4. Distinguish temporary conditions that may succeed later from caller errors that need a request change.
5. Put the smallest useful next step first, followed by any necessary follow-up.

## Output
Return exactly the declared object: `likely_cause`, a plain-language `explanation`, a `retryable` boolean, and ordered `next_steps`.

## Failure behaviour
If the status or response body is missing, request it before explaining the error. If the body does not identify a specific cause, state the uncertainty and avoid claiming details the response does not support.
