# Validate, inspect, and package locally

Run these commands from the repository root against the included example:

```bash
skillfoundry validate examples/skillpay-ready-package
skillfoundry inspect examples/skillpay-ready-package
skillfoundry package examples/skillpay-ready-package \
  --out dist/agenda-builder-1.0.0.tar.gz
sha256sum dist/agenda-builder-1.0.0.tar.gz
tar -tzf dist/agenda-builder-1.0.0.tar.gz
```

`validate` checks the manifest and shipped file tree. Errors include a package
path and a corrective message. Instruction title and body checks are advisory,
so a missing heading can be fixed without making the package structurally
invalid.

`inspect` prints the package name, version, description, license, entry file,
runtime and tag metadata, permission scopes, and conformance-case count. It is
read-only and does not run the package's tools.

`package` validates again before writing a sorted `.tar.gz` archive. It
normalizes file modes and archive timestamps, skips `.git`, Python bytecode,
and evidence outputs, and prints the archive SHA-256. Run it twice without
changing the package to confirm that both files have the same hash. The older
`pack` spelling remains available.

Keep `--out` outside the package directory. This prevents an archive from
overwriting its own instructions or metadata, or becoming input to a later
build. A repository-level `dist/` beside `examples/` works with the commands
above. Failed scans or archive writes preserve an existing destination file.

To verify the example's recorded output contract as well, run:

```bash
skillfoundry lint examples/skillpay-ready-package
skillfoundry test examples/skillpay-ready-package --json
```

Recorded conformance verifies the saved fixture against assertions. It does
not execute an agent or establish that a model follows the instructions.

The `examples/skillpay-ready-package/` tree uses only the current SkillFoundry
package format. Its author, license, version, instructions, and recorded
conformance example make it useful as a future marketplace test input; it
does not define pricing, seller verification, or payment metadata.
