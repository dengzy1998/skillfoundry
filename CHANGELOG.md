# Changelog

## 0.4.0 - 2026-11-29

- Added `skillfoundry package` as the preferred deterministic archive command;
  kept `pack` as an alias and report the archive SHA-256.
- Excluded pytest cache data from package archives so test-run metadata is not
  shipped with the skill.
- Hardened package layout checks for portable paths, case-insensitive
  collisions, symlink escapes, unsupported directory symlinks, special files,
  and non-UTF-8 instruction entries.
- Improved metadata checks for credential-free HTTP(S) URLs, hostname scopes,
  environment variable names, executable names, and duplicate YAML keys.
- Added non-leaking scans for common credential formats and literal credential
  assignments. Findings identify a path and line without echoing the value.
- Added instruction title/body completeness advisories and sanitized,
  line-oriented YAML validation messages.
- Added a SkillPay-ready standard package example for future marketplace work;
  it intentionally defines no marketplace or payment contract.
- Added local command examples and v0.4 migration notes.
- Preserved YAML merge-key compatibility while rejecting duplicate explicit
  keys. Added scans for quoted credential keys and blocking unreadable-file
  errors with sanitized diagnostics.
- Prevented archive output inside the input package and verified that failed
  writes preserve previous output and remove temporary files.

See [docs/migration-v0.4.md](docs/migration-v0.4.md) for compatibility details.
