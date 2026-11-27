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
skillfoundry pack     my-skill --out my-skill-0.1.0.tar.gz
```

Attach the evidence bundle to your release or submission: it states what
was checked, with which tool version, and what passed.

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
