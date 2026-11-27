# Test Gap Finder

## Goal
Review a module outline (files, public functions, existing test names) and report where behaviour is untested, in the order a reviewer should care about.

## Inputs
A JSON object with `module` (name), `functions` (array of {name, description}) and `existing_tests` (array of test names).

## Procedure
1. For each public function, list the behaviours its description implies: happy path, boundary values, error paths, empty inputs.
2. Mark which behaviours no existing test name plausibly covers.
3. Raise priority for error paths in code that touches money, files, network or user data.
4. Group gaps by area (function or subsystem), each with concrete test names to add — written as test titles, not vague advice.
5. Skip style and coverage-percentage commentary.

## Output
Emit exactly the declared output object: a `gaps` array. Each gap names the area, the missing tests as titles, and a priority.

## Failure behaviour
If `existing_tests` is empty, still report gaps but cap priorities at medium unless the function handles payments or destructive file operations.
