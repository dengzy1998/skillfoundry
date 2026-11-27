# SemVer Bump

## Goal
Calculate the next semantic version for a release without editing project files.

## How it works
This skill ships a deterministic tool, `tools/run.py`. The agent collects the declared input, runs the tool, and returns its JSON output unchanged.

Major, minor and patch bumps reset lower components and drop prerelease and build metadata. A prerelease bump on a stable version increments the patch first and starts `rc.1`, or the supplied `preid` followed by `.1`. On an existing prerelease, the tool increments a numeric suffix matching `preid`; otherwise it replaces the prerelease with `preid.1`. Build metadata is always dropped. A supplied `preid` must contain valid dot-separated prerelease identifiers.

## Procedure
1. Collect `version` and `bump`, with optional `preid` (default `rc`).
2. Pass one JSON object to `python3 tools/run.py` through standard input.
3. Return the previous version, calculated version and selected bump.

## Output
The declared output object: `previous` (the original input), `version` (the result), and `bump`.

## Failure behaviour
If the input is not a JSON object, required values are missing, values have the wrong types, or the version, bump or prerelease identifier is invalid, the tool writes a JSON error object to standard error and exits with code 1. Report that error instead of guessing a version.
