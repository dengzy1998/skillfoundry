# Migrating to SkillFoundry 0.4

SkillFoundry 0.4 keeps the existing package directory shape and the `pack`
command. The new `package` command is the preferred spelling and accepts the
same `PACKAGE --out ARCHIVE.tar.gz` arguments. Existing scripts can keep using
`pack`.

Validation now checks that metadata URLs are absolute HTTP or HTTPS URLs
without embedded credentials, network entries are hostnames, environment
entries are variable names, and command entries are single executable names.
Duplicate manifest keys are rejected with a line and column. Correct invalid
metadata instead of relying on YAML's former last-key-wins behavior.
YAML anchors and merge keys remain supported, including explicit overrides
of inherited defaults. Repeating an explicit key is still an error.

Package validation also checks the full shippable file tree. Remove escaping
symlinks, directory symlinks, special files, and paths that collide on
case-insensitive filesystems. Likely credentials in package text files block
validation and packaging. Findings identify the path and line but never print
the matched value. Replace sample credentials with explicit placeholders.
Quoted JSON/YAML credential keys are checked too. An unreadable shipped file
blocks scanning instead of being silently skipped.

An empty instruction entry is an error. A missing level-one title or body is a
warning, and `PackageResult.warnings` exposes these separately from blocking
errors. Existing packages with optional `tools/`, `fixtures/`, `tests/`, or
`examples/` directories remain valid; these directories are not made mandatory.

The archive still uses the deterministic tar.gz format. It excludes `.git`,
`__pycache__`, `.pytest_cache`, bytecode, and evidence outputs, and now reports
a SHA-256 after successful creation. The manifest's custom `x-...` fields
remain preserved for future integrations.

Place archive output outside the input package, for example
`skillfoundry package examples/skillpay-ready-package --out dist/agenda.tar.gz`.
Writing an archive inside its source directory is now rejected to prevent
source overwrites and artifacts being included in later builds. Existing
destinations outside the input directory are still replaced atomically.
