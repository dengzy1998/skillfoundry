# Authoring a skill package

## 1. Scaffold

```bash
skillfoundry init my-skill --template basic     # instructions only
skillfoundry init my-skill --template tool      # ships a tool script
skillfoundry init my-skill --template research  # network-using example
```

Every template produces a package that already passes `validate`, `lint`
and `test` — start from green, stay green.

## 2. Write the instructions

`SKILL.md` is what the agent runtime reads. Write it for the agent: goal,
inputs, step-by-step procedure, output format, failure behaviour. Keep it
free of anything you would not declare: if the procedure needs a website,
a file, an env var, or a command, it belongs in `permissions` too — the
linter will remind you by flagging the mismatch.

## 3. Declare minimal, honest permissions

Start from nothing and add what the instructions actually use:

```yaml
permissions:
  filesystem: { read: ["fixtures/**"], write: [] }
  network: { allow: "none" }
  env: []
  commands: []
```

A small declared surface is a feature: reviewers and judges can see at a
glance what your skill intends to touch.

For applications that choose permissions at runtime, start with a built-in
template instead of assembling an unrestricted block. The four profiles are
available from `skillfoundry.permissions` and are ordered from least to most
privileged:

```python
from skillfoundry.permissions import authorize, get_profile, validate_profile

profile = get_profile("contributor")
assert not validate_profile(profile)
if authorize(profile, "filesystem.write", "workspace/output/result.json"):
    write_result()
```

Every omitted scope is denied. The evaluator rejects absolute paths, `..`
traversal, shell arguments disguised as command names, and URL-shaped network
targets. Keep the profile decision next to the code that performs the action.

## 4. Add fixtures and conformance cases

A conformance case pins down one behaviour. Two styles:

**Recorded mode** — you record the expected tool output once; the runner
checks the package's declared output schema and content assertions against
it. Good for instruction-only skills and API-shaped outputs.

```yaml
- id: summary-shape
  fixture: sample
  recorded: true
  expect:
    output_matches_schema: true
    output_not_contains: ["API_KEY", "password"]
```

with `fixtures/sample/tool-output.json` holding the recorded output.

**Executed mode** — the runner executes your tool script in a sandbox with
the case input on stdin and checks what it really does:

```yaml
- id: echo-json
  run: tools/run.py
  input: { text: "hello" }
  expect:
    exit_code: 0
    output_matches_schema: true
    max_files_changed: 0
```

## 5. Verify and pack

```bash
skillfoundry validate my-skill
skillfoundry lint     my-skill
skillfoundry test     my-skill
skillfoundry verify   my-skill --out evidence/   # evidence.json + report.html
skillfoundry inspect  my-skill
skillfoundry package  my-skill --out dist/my-skill-0.1.0.tar.gz
```

Attach the evidence bundle to your release or submission: it states what
was checked, with which tool version, and what passed.

`validate` checks metadata and package files, then reports advisory instruction
warnings without failing the package. `package` refuses structural errors and
likely credentials, and writes the same deterministic archive on repeat runs.
Use `pack` as a backwards-compatible alias. See [packaging examples](packaging.md).

## Worked mini-example

`skill.yaml`:

```yaml
name: word-count
version: 0.1.0
description: Counts words and lines in a text passed as input.
runtimes: [{ name: generic }]
permissions:
  filesystem: { read: [], write: [] }
  network: { allow: "none" }
  env: []
  commands: ["python3"]
inputs:  { type: object, required: [text], properties: { text: { type: string } } }
outputs: { type: object, required: [words, lines],
           properties: { words: { type: integer }, lines: { type: integer } } }
tags: [text, utility]
```

`tools/run.py`:

```python
import json, sys
data = json.load(sys.stdin)
text = data["text"]
print(json.dumps({"words": len(text.split()), "lines": text.count("\n") + 1 if text else 0}))
```

`tests/conformance.yaml`:

```yaml
- id: counts
  run: tools/run.py
  input: { text: "one two\nthree" }
  expect:
    exit_code: 0
    output_matches_schema: true
    output_contains: ["\"words\": 3"]
```

That is a complete, verifiable package: manifest, instructions, a tool, and
a test that proves the declared contract on a controlled input.

## Adapting learned skills

The Muse learned-skill template keeps instructions in `SKILL.md` beside a
`skill.yaml` containing discovery fields such as `title`, `category`, and
`include_in_prompt`. Existing custom skills also use frontmatter or reference
folders. Treat these as authoring references, not as interchangeable schemas:
SkillFoundry requires a kebab-case `name`, SemVer `version`, and `description`.
Add those fields and declare the actual permissions before validation. Optional
metadata and unknown extension fields are preserved.

Copy the reusable method rather than conversation logs, private account details,
or real credentials. Remove unfilled template comments, state inputs and expected
results, and keep secrets outside the package. Use explicit placeholders in
sample configuration. A saved fixture tests the output contract; label agent
behavior as untested until an actual runtime has exercised it.
