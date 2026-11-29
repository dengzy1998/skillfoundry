# SkillFoundry — build specification

**One-liner:** Agent skills you can test. A package format for AI-agent skills with declared
permissions, conformance tests that run in controlled fixtures, and portable proof-of-run
evidence reports (the "Proofloop" engine).

**Honest claim (never exceed this in docs):** SkillFoundry verifies whether an agent skill
package satisfies its *declared contract* under a *controlled fixture* — manifest validity,
permission declarations, instruction safety lint, fixture-based conformance checks, and
deterministic output assertions. It does NOT judge subjective output quality and does NOT
guarantee an agent is "safe".

## Package format (a "skill package" is a directory)

```
my-skill/
  skill.yaml        # manifest (see schema below)
  SKILL.md          # the instructions an agent runtime loads
  tools/            # optional helper scripts the skill ships
  fixtures/         # fixture inputs + recorded tool responses for tests
  tests/
    conformance.yaml  # conformance test definitions
  examples/         # optional example inputs/outputs
```

### skill.yaml manifest fields
- `name` (kebab-case, required), `version` (semver, required), `description` (required)
- `license` (SPDX id, default MIT), `authors` (list), `homepage`, `repository`
- `runtimes`: list of {name: claude-code|codex|cursor|generic, min_version?}
- `permissions`: {filesystem: {read: [globs], write: [globs]}, network: {allow: [hosts] or "none"},
  env: [names the skill may read], commands: [executables it may run]}
- `inputs`: JSON-Schema object for skill inputs
- `outputs`: JSON-Schema object for declared outputs
- `tags`: list of strings
- `entry`: path to SKILL.md (default "SKILL.md")

### Conformance tests (tests/conformance.yaml)
A list of cases. Each case: `id`, `description`, `fixture` (dir under fixtures/),
`input` (object), `expect` with any of:
- `files_exist`: [paths]
- `files_match_schema`: {path: schema-name-or-inline}
- `output_matches_schema`: true (validate produced output object against manifest outputs schema)
- `output_contains`: [strings] / `output_not_contains`: [strings] (e.g. secret patterns)
- `max_files_changed`: int, `forbidden_paths_touched`: [globs]
- `exit_code`: int for tool scripts
Cases run in **fixture mode**: the package's declared tool scripts are executed against
fixture inputs in a sandboxed temp copy; recorded tool responses in the fixture are used
where a case declares `recorded: true`. No LLM is invoked — conformance is deterministic.

## CLI (`skillfoundry`, Python 3.10+, deps: pyyaml; jsonschema optional-but-used-if-present)

- `init <dir> [--template basic|tool|research]` — scaffold a package
- `validate <pkg>` — manifest schema + structural checks; exit code & readable errors
- `lint <pkg>` — instruction safety lint: secret exfiltration patterns, undeclared network
  hosts mentioned in SKILL.md vs permissions.network, instructions asking for env vars not
  declared, prompt-injection red flags (e.g. "ignore previous instructions" aimed at the host),
  absolute paths, destructive commands not declared in permissions.commands
- `test <pkg> [--json]` — run conformance cases in sandbox; per-case pass/fail
- `verify <pkg> [--out DIR]` — validate + lint + test, then emit an **evidence bundle**:
  `evidence.json` (machine-readable: manifest hash, timestamps, per-check results, environment)
  and `report.html` (single-file static report, no external assets)
- `inspect <pkg>` — print a human summary (metadata, permissions surface, runtimes, test count)
- `diff <old-pkg> <new-pkg> [--json]` — compare two package versions: metadata, runtimes,
  tags, permissions (flagging a widened declared surface), input/output contract changes,
  conformance case changes, and file inventory; exit 0 when identical, 1 when different
- `package <pkg> --out file` — validate and create a deterministic .tar.gz (sorted entries,
  normalized modes and timestamps, package SHA-256); `pack` remains an alias
- `catalog build <dir-of-packages> --out site/` — static catalog site (index.html + one page
  per skill) generated from manifests; pure static, no JS frameworks
- `doctor` — environment self-check

## Reference skill library (`skills/` in repo root)
44 real, useful skill packages across categories (research, coding, content, data, devops,
media, productivity), each complete: manifest with honest permissions, SKILL.md instructions
a runtime could actually follow, fixtures, and >=2 conformance cases that PASS in fixture mode.

## Permission-template library

`skillfoundry.permissions` contains four immutable profiles: `read-only-analyst`,
`contributor`, `maintainer`, and `admin`. `authorize(profile, action, target)`
uses exact environment-variable and command matches, hostname scopes, and
relative `workspace/` filesystem globs. Unknown actions, unknown profiles,
absolute paths, traversal paths, malformed scopes, and unlisted resources are
denied. `validate_profile` rejects scopes that could escape the workspace or
smuggle shell arguments into command permissions.

## Repo layout
```
skillfoundry/           # Python package and permission templates
tests/                  # pytest suite for the tool itself
skills/                 # 44 reference packages
examples/               # a worked example + sample evidence report
docs/                   # format, authoring, packaging, migration, security, and faq
action/                 # GitHub Action (action.yml + README) wrapping `verify`
README.md  LICENSE(MIT)  .gitignore  pyproject.toml  SPEC.md(this file)
```

## Quality bar
- pytest suite for the tool itself: aim 250+ tests, all passing, recorded in BUILD-LOG.md
- Every reference skill passes `validate`, `lint` (clean or explicitly-justified warnings), `test`
- README: EN primary + 中文 section; quickstart in <5 commands; no hype claims beyond the honest claim
- No secrets, no network calls in tests, deterministic pack output
