# Build log

## Stage 1 — 2026-11-27

Implemented the Python package metadata and console entry point, structured
manifest validation with defaults, package structure checks, and the `validate`,
`inspect`, and `doctor` commands. Added the MIT license and Python ignore rules.

Validation covers SemVer, kebab-case names, runtime declarations, permission
shapes, JSON-Schema object fields, portable entry paths, YAML errors, and package
structure. JSON-Schema interpretation and conformance execution are future stages;
`inspect` counts the cases in a conformance YAML list.

Test result: **258 passed** (Python 3.12.3, pytest 9.2.0).

Both `python3 -m pytest` and `~/.local/bin/pytest` initially failed to import
pytest because this environment omitted its existing user site-packages from
the Python search path. The successful command was:

```sh
PYTHONPATH=/home/hatch/.local/lib/python3.12/site-packages python3 -m pytest
```

The suite uses local temporary fixtures and makes no network calls.

## Stage 2b — 2026-11-27

Added `verify` evidence generation with a self-contained HTML report, deterministic
tar.gz packaging, and `init` scaffolds for basic, tool, and research templates.
Each scaffold includes a passing conformance case; the tool example exercises a
JSON echo script and the research example declares its Crossref host permission.

Validation: **292 passed** with
`PYTHONPATH=$HOME/.local/lib/python3.12/site-packages ~/.local/bin/pytest -q`.

## Stage 3a — 2026-11-27

Added `catalog build <dir> --out DIR` to scan valid skill packages, run lint
and conformance checks, and write a self-contained HTML catalog, per-skill
detail pages, and `catalog.json`. Invalid package directories are listed in
the catalog's skipped summary. Added fixture coverage for two passing packages,
one invalid directory, the command output, and HTML escaping.

## Stage 3–4 + review — 2026-11-27 (final)

- Catalog generator (`catalog build`): static index + per-skill pages + catalog.json; verified over the full library: **24 skills, 0 skipped**.
- GitHub Action (`action/`): composite action running `verify` in CI and uploading the evidence bundle.
- Docs: `docs/format.md`, `docs/authoring.md`, `docs/security-model.md`, `docs/faq.md`; README (EN + 中文 section); worked example evidence bundle under `examples/csv-profiler-evidence/`.
- Reference library: **24 skill packages** (12 recorded-mode instruction skills, 12 executed-mode tool skills). Verified end-to-end with the shipped CLI: **24/24 pass validate + lint + test** (2+ conformance cases each).
- Xingchi review pass over the core package: fixed a pack bug (`Path` argument resolved via `.root`), and hardened the runner/pack against path traversal and symlink escapes (case paths, fixture paths, expectation paths, copy cycles), verified environment scrubbing, archive mode normalisation for determinism, and fixed schema type confusion (booleans no longer satisfy integer/number). +57 regression tests.
- Final suite: **351 passed** (Python 3.12.3, pytest 9.2.0), re-run and confirmed by the coordinating agent.
- Build provenance: core engine, lint, runner, verify, pack, init and catalog were built by Xingchi (gpt-6.1-sol) across staged sessions; docs, README, the action definition and the 24 reference packages were authored by Muse after repeated Xingchi session stalls, then verified with the shipped tooling itself.
- Published 2026-11-27 under Zhiyong's standing GitHub authorization: https://github.com/dengzy1998/skillfoundry (public, MIT, topics: ai-agents, agent-skills, mcp, developer-tools, testing, python, cli). Local commit ebf8cc0.

## v0.2.0 — 2026-11-27 (expansion)

- New engine capability: `skillfoundry diff OLD NEW [--json]` (`skillfoundry/diff.py`,
  CLI wiring in cli.py) — compares two package versions across metadata, runtimes,
  tags, permissions (with an explicit widened/narrowed verdict on the declared
  surface), input/output contract schemas, conformance cases (added/removed/changed
  by id), and file inventory. Exit 0 when identical, 1 when different. +21 tests
  (`tests/test_diff.py`); spot-verified by hand: identical packages report
  "No differences." (exit 0), and a copy with an added network host reports the
  widening (exit 1).
- Reference library 24 -> **36 packages**. New executed tools: semver-bump,
  todo-scanner, slug-maker, markdown-toc, json-diff-summary, isbn-check,
  color-contrast, redact-secrets. New recorded instruction packs:
  incident-postmortem, api-error-explainer, standup-notes, flashcard-maker.
  All 36 verified end-to-end with the shipped CLI: **36/36 pass validate +
  lint (zero findings) + test**; `catalog build` over the library: 36 built,
  0 skipped.
- Final suite: **372 passed** (351 + 21 diff tests), re-run and confirmed by
  the coordinating agent after all changes, including the 0.2.0 version bump.
- Build provenance: the diff engine and all 12 new packages were built by
  Xingchi (gpt-6.1-sol) in staged sessions against a written format spec.
  One packs session died at startup on a relay reconnect error and was
  relaunched once; the relaunch completed all six of its packs. Every pack
  and the diff command were independently re-verified by the coordinating
  agent (per-pack validate/lint/test plus functional spot checks of
  redact-secrets and semver-bump). README/SPEC updates and this log entry
  were written by the coordinating agent.

## v0.3.0 — 2026-11-27 (permission templates and library expansion)

- Added `skillfoundry.permissions`, an immutable permission-template library
  with `read-only-analyst`, `contributor`, `maintainer`, and `admin` profiles.
  Filesystem grants are limited to relative `workspace/` globs; environment
  variables and commands use exact names; network grants use hostname scopes.
  Unknown profiles/actions, omitted scopes, unsafe paths, malformed profile
  scopes, and command-argument escalation attempts fail closed. Added the
  `permissions list` and `permissions check` CLI commands.
- Added per-profile allow/deny coverage and negative tests for traversal,
  absolute paths, URL-shaped network targets, undeclared environment secrets,
  shell arguments, `sudo`, malformed custom profiles, and unknown profiles.
- Reference library count: **36 -> 44 packages**. Added
  `dependency-license-audit`, `git-branch-namer`, `html-to-markdown`,
  `language-detector`, `meeting-agenda`, `regex-explainer`, `sql-query-review`,
  and `yaml-normalizer`. All 44 packages pass `validate`, `lint`, and `test`;
  catalog build reports **44 built, 0 skipped**.
- Updated README, SPEC, and authoring, format, security-model, and FAQ docs for
  the templates and 44-pack library. Bumped the package and CLI version to
  **0.3.0**.
- Regression suite: **372 passed before -> 411 passed after** (Python 3.12.3,
  pytest 9.2.0); full suite green after the final changes. `git diff --check`
  passed. Local high-confidence credential-signature scan: **clean**.
- Work stayed local. Nothing was pushed or published.

## v0.4.0 — 2026-11-29 (production packaging and regression hardening)

- Added `skillfoundry package` as the preferred distribution command while
  retaining `pack` as an alias. Archives have sorted PAX entries, normalized
  modes and timestamps, zeroed ownership metadata, atomic output replacement,
  and a reported SHA-256.
- Expanded package validation across the full shipped tree: portable member
  names, case-insensitive and Unicode normalization collisions, internal file
  symlink rules, symlink escapes and loops, special files, entry encoding, and
  non-empty instruction content.
- Tightened manifest metadata checks for credential-free HTTP(S) URLs,
  hostname-only network scopes, atomic environment and command entries, and
  duplicate YAML keys. YAML and file errors now give line-oriented or
  corrective messages without echoing source values.
- Added common credential pattern checks to validation and packaging. Findings
  report only the file, line, and category. No credentials were rotated.
- Added instruction completeness advisories, a locally verifiable
  `examples/skillpay-ready-package/`, a packaging guide, migration notes, and
  `CHANGELOG.md`.
- Regression suite: **411 passed before -> 490 passed after** (+79 focused
  tests). Python 3.12.3, pytest 9.2.0. Full suite, `compileall`, and
  `git diff --check` passed.
- All 44 reference packages passed validation with zero lint errors or
  instruction warnings. The SkillPay-ready example passed validation, lint,
  and its recorded conformance case. Two local package commands produced
  byte-identical archives.
- Credential signature scan: working tree clean. Pre-release Git history scan:
  3 reachable commits and 198 unique text blobs, with zero candidate findings.
- Delivery: the source, docs, examples, and tests are complete, but staging was
  blocked because `.git` is mounted read-only and Git could not create
  `.git/index.lock`. No release commit was created and no push was attempted.

### Resume 3 — independent verification and edge-case fixes

- Verified on-disk status and diff first. Independently reproduced **490
  passing tests** using the existing user site-packages on `PYTHONPATH`.
- Preserved YAML merge-key compatibility alongside duplicate-key rejection;
  added quoted credential-key detection and fail-closed unreadable-file
  scanning. Secret lint findings now identify their source file.
- Prevented archives from overwriting source-tree files and verified atomic
  output preservation on injected write failures. Documented the output-path
  restriction as a migration change.
- Read the requested Muse template and existing custom skills as authoring
  references; documented schema differences and added local SkillPay-example
  commands with recorded-fixture limitations.
- Added **21 tests** this resume. Final full suite: **511 passed**, **100
  above the 411-test v0.3 baseline**. No tracked baseline test functions were
  removed. `compileall` and `git diff --check` passed.
- All **44 reference skills** passed validation, lint, and conformance. The
  SkillPay example passed local CLI checks and two archives matched byte for
  byte, with normalized archive metadata.
- Worktree scan: **241 files, zero candidates**. Reachable history scan:
  **198 unique text blobs, zero candidates**. Both scans use the local
  credential heuristics and do not prove absence of unfamiliar secret formats.
- Fresh staging attempt failed with exit 128 because `.git/index.lock` could
  not be created on the read-only `.git` mount. No commit or push occurred;
  the existing standing GitHub authorization remains sufficient once the
  environment allows delivery.
