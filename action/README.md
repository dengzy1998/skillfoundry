# SkillFoundry Verify — GitHub Action

Runs `skillfoundry verify` on a skill package in CI: manifest validation,
instruction-safety lint, and fixture-based conformance tests. The run produces
an **evidence bundle** (`evidence.json` + a self-contained `report.html`) that
is uploaded as a workflow artifact, and the job fails if the verdict is `fail`.

## Usage

Your workflow must check out the repository **before** using this local
action (the action lives in the SkillFoundry repo under `action/`; vendor it
into your repo or reference it from a checkout of SkillFoundry).

```yaml
name: skill-check
on: [pull_request]

jobs:
  verify-skill:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./action
        with:
          package-path: skills/my-skill
          # python-version: "3.12"        # optional
          # evidence-dir: evidence        # optional
```

## Inputs

| Input | Required | Default | Meaning |
|---|---|---|---|
| `package-path` | yes | — | Directory containing `skill.yaml` |
| `python-version` | no | `3.12` | Python for the runner |
| `evidence-dir` | no | `skillfoundry-evidence` | Output directory for the bundle |

## What you get

- A failing job when validation errors, lint errors, or conformance failures exist.
- The `skillfoundry-evidence` artifact: `evidence.json` (machine-readable
  results, manifest hash, environment) and `report.html` (human-readable,
  single file, no external assets) — attach it to releases or submissions as
  proof of what was checked, when, and with what result.
