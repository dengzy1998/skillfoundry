# Environment Doctor

## Goal
Given a probe report (tool versions, missing binaries, failed checks, disk and network facts), produce a diagnosis a developer can execute top to bottom.

## Inputs
A JSON object with `probes`: array of {name, ok (bool), detail}.

## Procedure
1. status is broken if any failing probe blocks builds or tests; degraded if workarounds exist; healthy if all probes pass.
2. One finding per failing probe: the problem in plain words and the single most likely fix.
3. Order findings by severity, and by dependency (fix the runtime before its packages).
4. Do not recommend reinstalling everything; prefer the smallest fix the detail supports.
5. Ignore passing probes except to confirm status.

## Output
Emit exactly the declared output object: `status`, `findings`.

## Failure behaviour
If probes is empty, return status degraded with one finding asking for a probe report.
