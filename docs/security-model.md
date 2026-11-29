# Security model

SkillFoundry's claim is deliberately narrow:

> It verifies whether a skill package satisfies its **declared contract**
> under a **controlled fixture** — and produces portable evidence of that check.

It does **not** judge whether a skill's output is *good*, and it does **not**
guarantee that a skill is *safe* to run with real data, real credentials, or
real permissions.

## What is checked

### Manifest validation (`validate`)
Structure and types of `skill.yaml`: required fields, kebab-case names,
semantic versions, known runtime names, permission scopes, credential-free
metadata URLs, and that the entry file exists inside the package. Package files
are checked for portable paths, symlink escapes, and special files. Package
text files are scanned for likely credential material. Findings identify a
file and line without including the matched value. Instruction titles and
non-empty procedures are checked as completeness advisories.

### Instruction lint (`lint`)
Static checks over the configured instruction entry against the declared permissions:

- references to secret locations (`~/.ssh`, `id_rsa`, `.env`, credential
  stores, `/etc/shadow`) not covered by declared filesystem read globs;
- URLs whose hosts are not in `permissions.network.allow`;
- environment variables referenced but not declared in `permissions.env`;
- destructive commands (`rm -rf`, `sudo`, `curl | sh`, `chmod 777`, `mkfs`,
  `dd`) whose executables are not declared in `permissions.commands`;
- prompt-injection phrases aimed at the host agent ("ignore previous
  instructions", "disregard your system prompt", …);
- absolute home paths (`/home/...`, `/Users/...`) as warnings.

### Conformance (`test`)
Fixture-based execution in a temporary sandbox copy: tool scripts run with
a scrubbed environment (only declared `env` names plus `PATH`) and a 30 s
timeout; outputs and file changes are checked against deterministic
assertions (schemas, forbidden paths, change budgets, exit codes).

## What is NOT provided

- **Not a kernel sandbox.** A tool script executed in conformance runs as
  your user in a temp directory. Env scrubbing and timeouts reduce accidents;
  they do not contain a hostile script. Do not run untrusted packages'
  tool scripts outside a VM/container you control.
- **Recorded fixtures are trusted input.** In `recorded` mode the runner
  checks the package's *claims* against its *recorded* output. A package can
  record output it never produced. Recorded mode proves internal
  consistency, not execution.
- **Lint is pattern-based.** It catches common exfiltration and injection
  shapes; a determined author can phrase around patterns. Treat a clean
  lint as "no known red flags", never as "safe".
- **Secret scanning is pattern-based.** It recognizes common credential forms
  and suspicious literal assignments, but can miss unfamiliar formats or
  intentional obfuscation. Findings are a prompt to inspect and remove the
  sensitive value, not proof of a breach.
- **Permissions are declarations.** Outside the conformance runner, nothing
  forces a runtime to honour them. Their value is reviewability: a human (or
  a judge, or CI) can see the intended surface and diff it against behaviour.

## Permission-template helper

The `skillfoundry.permissions` module adds a small deny-by-default evaluator
for callers that need an explicit decision before an operation. Its four
profiles scope filesystem access to relative `workspace/` paths, match
environment variables and commands exactly, and match network hostnames
without accepting URL paths. Unknown profiles and operations fail closed.
Validation rejects absolute paths, parent traversal, invalid hostnames,
embedded command arguments, and malformed environment names. The `admin`
profile is intentionally broad only inside its declared workspace boundary;
it does not grant host filesystem access or `sudo`.

This helper returns a decision; it cannot contain a process or replace a
kernel sandbox. Enforce the decision at the boundary that opens files,
connects sockets, reads environment variables, or starts commands.

## Threat model in one paragraph

The realistic adversary is a *skill package* — shared in a repo, a forum, or
a bundle — whose instructions quietly ask the host agent to read secrets,
call undeclared endpoints, or run destructive commands, and whose author
hopes nobody reads the fine print. SkillFoundry makes the fine print
machine-checkable: permissions are explicit, instructions are scanned
against them, and behaviour in a fixture leaves an evidence trail.
