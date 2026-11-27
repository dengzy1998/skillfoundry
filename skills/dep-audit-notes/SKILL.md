# Dependency Audit Notes

## Goal
Given a list of dependencies with versions and last-release dates, produce audit notes a maintainer can act on — not a raw scanner dump.

## Inputs
A JSON object with `dependencies`: array of {name, version, latest, last_release (ISO date), direct (bool)}.

## Procedure
1. Flag dependencies whose installed version is more than two major versions behind `latest`.
2. Flag dependencies with no release in over 24 months as maintenance risks.
3. Flag transitive-only duplicates (same capability provided by two packages) as removal candidates.
4. Order risks by severity; each issue states the concrete consequence, not just 'outdated'.
5. Recommendations must be executable: upgrade, replace (with what kind of alternative), pin, or remove — one line each.

## Output
Emit exactly the declared output object: `risks` and `recommendations`.

## Failure behaviour
If version fields are missing for a package, list it once under risks with severity low and issue `version data missing`. Never invent CVE identifiers.
