from __future__ import annotations

import pytest

from skillfoundry.package import load_package
from skillfoundry.pack import pack_package
from skillfoundry.secret_scan import scan_text


@pytest.mark.parametrize(
    "kind, parts",
    [
        ("private key", ("-----BEGIN ", "PRIVATE KEY-----")),
        ("AWS access key", ("AKIA", "0123456789ABCDEF")),
        ("GitHub token", ("ghp_", "0123456789abcdefghijklmnopqrstuvwxyzABCD")),
        ("Slack token", ("xoxb-", "1234567890-abcdefghijklmnopqrstuvwxyz")),
        ("Google API key", ("AIza", "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456789")),
        ("Stripe live key", ("sk_live_", "0123456789abcdef")),
        ("OpenAI API key", ("sk-proj-", "0123456789abcdefghijklmnopqrstuvwxyzABCDE")),
        ("JWT", ("eyJ", "abcdefghijk", ".", "abcdefghijk", ".", "abcdefghijk")),
        ("bearer token", ("Authorization: ", "Bearer ", "0123456789abcdefghijklmnopqrstuvwxyz")),
        ("credential assignment", ("API_KEY = ", '"correct-horse-battery-staple-2026"')),
        ("credential URL parameter", ("https://example.test/?access_", "token=secretvalue", "123456789")),
        ("URL credentials", ("https://user:", "password-value-123456", "@example.test")),
    ],
)
def test_scan_text_detects_common_credential_shapes_without_values(kind, parts):
    value = "".join(parts)
    findings = scan_text("SKILL.md", f"example: {value}")
    assert any(item.kind == kind and item.path == "SKILL.md" and item.line == 1 for item in findings)
    assert all(not hasattr(item, "value") for item in findings)


@pytest.mark.parametrize(
    "text",
    [
        "API_KEY = YOUR_API_KEY",
        "API_KEY = ${API_KEY}",
        'API_KEY = "example-token-value-123456789"',
        'TOKEN = "replace_me_before_use"',
        'PASSWORD = "dummy-password-value"',
        'API_KEY = "AAAAAAAAAAAAAAAAAAAAAAAAAAAA"',
        "AWS_KEY = AKIAIOSFODNN7EXAMPLE",
    ],
)
def test_scan_text_ignores_common_documentation_placeholders(text):
    assert scan_text("README.md", text) == []


@pytest.mark.parametrize("filename", [".env", ".env.production", ".env.local"])
def test_package_rejects_environment_files_even_when_empty(make_package, filename):
    root = make_package()
    (root / filename).write_text("", encoding="utf-8")
    result = load_package(root)
    assert not result.valid
    assert any(error.path == filename and error.code == "secret" for error in result.errors)


@pytest.mark.parametrize("filename", [".env.example", ".env.sample", ".env.template"])
def test_package_allows_named_environment_templates(make_package, filename):
    root = make_package()
    (root / filename).write_text("API_KEY=YOUR_API_KEY\n", encoding="utf-8")
    assert load_package(root).valid


def test_package_credential_errors_never_include_the_value(make_package):
    root = make_package()
    canary = "correct-horse-battery-staple-credential-123456"
    (root / "SKILL.md").write_text(f"# Example\n\nAPI_TOKEN = \"{canary}\"\n", encoding="utf-8")

    result = load_package(root)

    assert not result.valid
    rendered = "\n".join(str(error) for error in result.errors)
    assert "SKILL.md" in rendered and "line 3" in rendered
    assert "credential assignment" in rendered
    assert canary not in rendered


def test_pack_refuses_likely_credential_and_does_not_echo_it(make_package, tmp_path):
    root = make_package()
    canary = "private-token-that-must-not-be-reported-2026"
    (root / "fixtures").mkdir()
    (root / "fixtures" / "sample.txt").write_text(f"ACCESS_TOKEN={canary}\n", encoding="utf-8")

    with pytest.raises(ValueError) as error:
        pack_package(root, tmp_path / "package.tar.gz")

    assert "sample.txt:1" in str(error.value)
    assert canary not in str(error.value)
    assert not (tmp_path / "package.tar.gz").exists()


def test_pack_scans_before_writing_archive(make_package, tmp_path):
    root = make_package()
    (root / "tools").mkdir()
    header = "-----BEGIN " + "RSA PRIVATE KEY-----"
    (root / "tools" / "private.pem").write_text(header + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="private key"):
        pack_package(root, tmp_path / "private.tar.gz")

    assert not (tmp_path / "private.tar.gz").exists()


def test_secret_scan_checks_large_text_files_without_skipping_the_tail(make_package):
    root = make_package()
    canary = "large-file-token-value-0123456789"
    (root / "README.md").write_text("x" * (2 * 1024 * 1024 + 1) + f"\nAPI_TOKEN={canary}\n", encoding="utf-8")

    result = load_package(root)

    assert not result.valid
    assert any(error.path == "README.md" and error.code == "secret" for error in result.errors)
    assert canary not in "\n".join(error.message for error in result.errors)
