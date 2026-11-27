# Skill package format

A **skill package** is a directory an AI-agent runtime can load, that also
carries everything needed to check it mechanically: a manifest, declared
permissions, fixtures, and conformance tests.

## Directory layout

```
my-skill/
  skill.yaml          # manifest (required)
  SKILL.md            # instructions for the agent runtime (required; see `entry`)
  tools/              # optional helper scripts shipped with the skill
  fixtures/           # fixture inputs and recorded tool outputs for tests
  tests/
    conformance.yaml  # conformance cases
  examples/           # optional example inputs/outputs
```

## Manifest: `skill.yaml`

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | string | yes | kebab-case, unique per catalog |
| `version` | string | yes | Semantic version (`MAJOR.MINOR.PATCH`) |
| `description` | string | yes | One or two sentences; shown in catalogs |
| `license` | string | no | SPDX identifier, default `MIT` |
| `authors` | list of strings | no | Names or handles |
| `homepage` | string | no | URL |
| `repository` | string | no | URL |
| `runtimes` | list | no | Entries `{name, min_version?}`; `name` ∈ `claude-code`, `codex`, `cursor`, `generic` |
| `permissions` | object | no | See below; absent = most restrictive defaults |
| `inputs` | object | no | JSON Schema for the skill's inputs |
| `outputs` | object | no | JSON Schema for the skill's declared outputs |
| `tags` | list of strings | no | Free-form, used by catalogs |
| `entry` | string | no | Path of the instruction file, default `SKILL.md`; must resolve inside the package |

### `permissions`

```yaml
permissions:
  filesystem:
    read:  ["fixtures/**"]        # globs the skill may read
    write: ["out/**"]             # globs the skill may write
  network:
    allow: ["api.crossref.org"]   # hostnames, or the string "none"
  env: ["CROSSREF_MAILTO"]        # environment variables it may read
  commands: ["python3"]           # executables its instructions may invoke
```

Permissions are **declarations that are checked**, not a kernel sandbox:
the linter flags instructions that reach beyond them, and the conformance
runner executes tool scripts with an environment scrubbed to the declared
`env` names (plus `PATH`). See `security-model.md`.

## Conformance tests: `tests/conformance.yaml`

A YAML list of cases:

| Field | Meaning |
|---|---|
| `id` | Unique case id |
| `description` | Optional human note |
| `fixture` | Subdirectory of `fixtures/` copied into the sandbox before the run |
| `input` | JSON object passed to the tool script on stdin |
| `run` | Tool script path (relative to package root) to execute in the sandbox |
| `recorded` | If `true`, read output from the fixture's `tool-output.json` instead of executing |
| `expect` | Assertions, see below |

### `expect` keys

| Key | Type | Assertion |
|---|---|---|
| `files_exist` | list of paths | Each exists in the sandbox after the run |
| `files_match_schema` | map path → schema | File's parsed JSON matches the inline schema |
| `output_matches_schema` | bool | Tool output matches the manifest `outputs` schema |
| `output_contains` | list of strings | Each appears in the serialized output or changed files |
| `output_not_contains` | list of strings | None appears (e.g. secret patterns) |
| `max_files_changed` | int | Changed/created/deleted files ≤ this |
| `forbidden_paths_touched` | list of globs | No changed path matches |
| `exit_code` | int | Tool script exit code equals this |

Schemas use a JSON-Schema subset: `type`, `required`, `properties`, `items`,
`enum`, `pattern`, `minLength`/`maxLength`, `minimum`/`maximum`,
`additionalProperties`.

## Evidence bundle

`skillfoundry verify` writes:

- `evidence.json` — tool name/version, UTC timestamp, package name/version,
  SHA-256 of `skill.yaml`, environment (Python version, platform), per-stage
  results (validate / lint / conformance, with per-case detail), and a final
  `verdict` of `pass` or `fail`.
- `report.html` — the same results as one self-contained HTML file (inline
  CSS only, no external assets), suitable for attaching to a release, a
  bounty submission, or a pull request.

## Package archives

`skillfoundry pack` produces a deterministic `.tar.gz`: entries sorted by
path, zeroed timestamps and ownership, `.git`/`__pycache__` excluded. Two
packs of an unchanged tree are byte-identical, so an archive's hash is a
stable reference to an exact package version.
