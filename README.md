# SkillFoundry

**Agent skills you can test.** A package format for AI-agent skills with
declared permissions, conformance tests that run in controlled fixtures, and
portable proof-of-run evidence reports.

Most agent skills today are a folder with an instruction file. Nothing says
what the skill may touch, nothing checks that its instructions match its
declared surface, and nothing proves it still works after an edit.
SkillFoundry adds exactly those three things — without needing an LLM, an
API key, or a hosted service:

1. **A manifest** (`skill.yaml`) — name, version, runtimes, and an explicit
   **permissions** block: filesystem globs, network hosts, env vars, commands.
2. **An instruction linter** — scans `SKILL.md` against the declared
   permissions and flags secret-access patterns, undeclared hosts or env
   vars, destructive commands, and prompt-injection phrases.
3. **Conformance tests** — fixture-based cases that execute the skill's own
   tool scripts in a sandbox (scrubbed environment, timeout) or replay
   recorded outputs, then check deterministic assertions: output schemas,
   forbidden paths, change budgets, exit codes.
4. **An evidence bundle** — `skillfoundry verify` emits `evidence.json` +
   a self-contained `report.html` stating what was checked, when, and what
   passed. Attach it to a release, a PR, or a competition submission.

> **Honest scope:** SkillFoundry verifies that a package satisfies its
> *declared contract under a controlled fixture*. It does not judge whether
> output is *good*, and it is not a safety guarantee. See
> [docs/security-model.md](docs/security-model.md).

## Quickstart

```bash
python3 -m pip install .
skillfoundry init my-skill --template tool
skillfoundry validate my-skill
skillfoundry package  my-skill --out dist/my-skill-0.1.0.tar.gz
```

See the [local packaging guide](docs/packaging.md) for the matching `inspect`
example and deterministic archive verification.

## What's in the box

| Command | What it does |
|---|---|
| `init` | Scaffold a package (templates: `basic`, `tool`, `research`) |
| `validate` | Check metadata, package layout, instruction completeness, and likely embedded credentials |
| `lint` | Scan instructions against declared permissions |
| `test` | Run conformance cases in a sandbox |
| `verify` | All of the above + write an evidence bundle |
| `inspect` | Human summary of metadata, permission surface, runtimes, and test count |
| `diff` | Compare two package versions: permissions (widened surface flagged), contract, conformance cases, files |
| `package` | Validate and create a deterministic `.tar.gz`; `pack` remains an alias |
| `catalog build` | Generate a static catalog site from a folder of packages |
| `doctor` | Environment self-check |

Plus a **GitHub Action** ([action/](action/)) that runs `verify` in CI and
uploads the evidence bundle as an artifact.

## The library: 44 reference skills

[`skills/`](skills/) ships 44 complete packages — each with a manifest,
real instructions, fixtures, and passing conformance tests — across
research, coding, content, data, devops, media and productivity:
`paper-triage`, `citation-checker`, `csv-profiler`, `log-triage`,
`thread-splitter`, `changelog-writer`, `subtitle-qa`, `unit-converter`,
plus v0.2 additions `semver-bump`, `todo-scanner`, `markdown-toc`,
`json-diff-summary`, `isbn-check`, `color-contrast`, `redact-secrets`,
`incident-postmortem`, `api-error-explainer`, `flashcard-maker`,
and 18 more. v0.3 adds `dependency-license-audit`, `git-branch-namer`,
`html-to-markdown`, `language-detector`, `meeting-agenda`, `regex-explainer`,
`sql-query-review`, and `yaml-normalizer`. Browse them as a static site:

```bash
skillfoundry catalog build skills --out site/
```

## Permission templates

The `skillfoundry.permissions` library provides four immutable, reusable
profiles for callers that need to authorize an operation before executing it:

| Profile | Scope |
|---|---|
| `read-only-analyst` | Read `workspace/input/**` only |
| `contributor` | Read `workspace/**`, write `workspace/output/**`, run `python3` |
| `maintainer` | Read the workspace, write source/tests/docs, use listed service hosts and commands |
| `admin` | Read/write the workspace and use broad network access; host paths and `sudo` remain denied |

All omitted scopes deny by default. Paths must stay below `workspace/`,
network entries are hostnames, and environment variables and commands require
exact matches. Use `authorize(profile, action, target)` and
`validate_profile(profile)` from Python, or inspect them with
`skillfoundry permissions list` and `skillfoundry permissions check`.
Privilege-escalation attempts such as traversal paths, undeclared secrets,
and `sudo` fail closed.

## Documentation

- [Package format](docs/format.md) — manifest fields, conformance cases, evidence format
- [Authoring guide](docs/authoring.md) — from `init` to a verified package, with a worked example
- [Packaging guide](docs/packaging.md) — local `validate`, `inspect`, and `package` examples
- [v0.4 migration notes](docs/migration-v0.4.md) — validation and CLI changes
- [Security model](docs/security-model.md) — what is checked, what is not, and why
- [FAQ](docs/faq.md)

The `examples/skillpay-ready-package/` directory is a standard, locally
verifiable package example with version, license, author, instructions, and
conformance data. It gives future SkillPay work a reviewable package to build
on; it does not define marketplace, pricing, or payment behavior.

## Why

Agent skills and MCP tools are being shared at a pace nobody can review by
hand. "Trust me" does not scale; *checkable claims* do. A skill that declares
its permissions, ships tests for its contract, and carries evidence of its
last verification is one a stranger — or a judge, or CI — can evaluate in
minutes.

## 中文说明

SkillFoundry 给 AI agent 的「技能包」加了一层可验证性：每个技能包带一份
清单（`skill.yaml`），明确声明它能碰什么（文件、网络、环境变量、命令）；
自带说明文档安全扫描（对照声明检查说明里有没有偷偷读密钥、调未声明的
接口、下破坏性命令）；自带一致性测试（在受控沙箱/fixture 里跑它自己的
工具脚本，用确定性断言核对输出）；最后用 `verify` 生成一份可携带的
证据包（JSON + 单文件 HTML 报告），证明「这个包在何时、被检查了什么、
结果如何」；还有 `diff` 命令对比两个版本的技能包，把权限是否扩大、
输入输出契约和测试用例的变化逐项列清。全部离线、确定性运行，不需要
大模型和 API key。仓库内置 44 个完整示例技能包（论文筛选、CSV 画像、
日志分诊、字幕质检、密钥脱敏、事故复盘等），每个都通过了自检。它的边界也写得很清楚：只验证「声明与行为是否一致」，
不评判输出质量好坏，不承诺绝对安全。v0.3 还提供四个默认权限模板（只读分析、贡献者、维护者、管理员），
按工作区路径、网络主机、环境变量和命令逐项授权，缺省均拒绝。

## Development

```bash
python3 -m pip install -e '.[test]'
python3 -m pytest -q
```

## License

MIT © 2026 dengzy1998
