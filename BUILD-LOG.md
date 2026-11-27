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
