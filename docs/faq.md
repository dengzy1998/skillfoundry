# FAQ

**Why not just share a folder with a `SKILL.md`?**
You can — most skills today are exactly that. A package adds the parts a
folder lacks: declared permissions a reviewer can diff against the
instructions, fixtures and conformance tests that catch regressions, and an
evidence bundle that proves what was checked. The folder still works; the
package is the folder grown up.

**Which agent runtimes does it work with?**
The format is runtime-neutral. Manifests declare compatibility with
`claude-code`, `codex`, `cursor`, or `generic`. SkillFoundry itself never
runs an agent — it checks packages, so it works alongside any runtime that
can read a `SKILL.md`-style instruction file.

**Does it need an LLM or an API key?**
No. Validation, lint, and conformance are deterministic and offline. That
is the point: the checks are reproducible by anyone, including CI and
competition judges, with no model in the loop.

**What does "conformance" actually prove?**
That the package satisfies its *declared contract* under a *controlled
fixture*: output matches its schema, forbidden paths were not touched,
change budgets held, declared permissions match the instructions. It does
not prove the output is *good* — quality is still a human judgement.

**Are permissions enforced?**
They are enforced inside the conformance runner (scrubbed environment,
sandbox copy, timeouts) and *checked* everywhere else by the linter.
SkillFoundry is not a kernel sandbox; see `security-model.md` for the
exact boundaries.

**Can I reuse a permission policy in my application?**

Yes. Import `skillfoundry.permissions` for the `read-only-analyst`,
`contributor`, `maintainer`, and `admin` profiles. Call `validate_profile`
when loading a custom profile and `authorize` for each operation. The helper
denies omitted scopes and path or command escalation attempts; the caller
still enforces the returned decision.

**What are recorded fixtures?**
A case can replay a recorded `tool-output.json` instead of executing a
script — useful for instruction-only skills and API-shaped outputs.
Recorded mode proves internal consistency of the package's claims, not
execution; the evidence report says which mode each case used.

**How do I use it in CI?**
Use the bundled GitHub Action (`action/`) or run `skillfoundry verify` in
any CI and archive the evidence bundle. The command exits non-zero on a
`fail` verdict.

**How should versions work?**
Semantic versioning on the package. Bump the manifest `version` whenever
instructions, permissions, or tools change; the deterministic `pack`
archive hash identifies an exact tree, and `evidence.json` records the
manifest hash that was verified.

**Can I submit a skill to the catalog in this repo?**
Yes — add your package under `skills/`, make sure `skillfoundry verify`
passes, and open a pull request. The catalog site is generated from the
manifests with `skillfoundry catalog build skills --out site`.

**Is a passing verdict a safety guarantee?**
No. It means: no known red-flag patterns, permissions consistent with
instructions, and the declared contract held in fixtures. Read
`security-model.md` before running anyone else's tool scripts.
