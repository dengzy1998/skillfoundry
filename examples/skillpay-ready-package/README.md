# Local marketplace preparation example

This package is a credential-free agenda skill with author, license, version,
input and output contracts, instructions, and one recorded conformance case.
Use it as a future SkillPay integration fixture. It does not implement payment,
pricing, entitlement checks, seller identity, or marketplace publication.

From the SkillFoundry repository root:

```bash
skillfoundry validate examples/skillpay-ready-package
skillfoundry inspect examples/skillpay-ready-package
skillfoundry lint examples/skillpay-ready-package
skillfoundry test examples/skillpay-ready-package --json
skillfoundry package examples/skillpay-ready-package --out dist/agenda-a.tar.gz
skillfoundry package examples/skillpay-ready-package --out dist/agenda-b.tar.gz
sha256sum dist/agenda-a.tar.gz dist/agenda-b.tar.gz
cmp dist/agenda-a.tar.gz dist/agenda-b.tar.gz
tar -tzf dist/agenda-a.tar.gz
```

Both hashes should match. Archive members start with `skillpay-ready-package/`,
the input directory name. The manifest identity is `agenda-builder` at `1.0.0`.
Keep the source directory name fixed when comparing archive bytes.

The recorded case checks a saved response against the output contract. It
does not call an agent or prove model behavior. Any later marketplace adapter
should preserve this distinction and define its own payment contract separately.
