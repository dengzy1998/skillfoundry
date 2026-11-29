"""Release regressions for compatibility, redaction, and source preservation."""

import json
from pathlib import Path
import tarfile

import pytest

from skillfoundry.cli import main
from skillfoundry.lint import lint_package
from skillfoundry.manifest import load_manifest
from skillfoundry.pack import pack_package
from skillfoundry.package import load_package
from skillfoundry.secret_scan import SecretScanError, scan_files, scan_text


@pytest.mark.parametrize("separator", [": ", " = "])
@pytest.mark.parametrize("quote", ['"', "'"])
def test_quoted_credential_keys_are_detected(separator, quote):
    canary = "opaque-credential-value-0123456789"
    text = f"{quote}api_key{quote}{separator}{quote}{canary}{quote}"
    findings = scan_text("settings.json", text)
    assert any(item.kind == "credential assignment" for item in findings)
    assert canary not in repr(findings)


@pytest.mark.parametrize("quote", ['"', "'"])
def test_quoted_credential_placeholders_remain_usable(quote):
    assert scan_text("settings.json", f"{quote}api_key{quote}: {quote}YOUR_API_KEY{quote}") == []


@pytest.mark.parametrize("merge", ["*defaults", "[*defaults, *fallback]"])
def test_yaml_merges_preserve_safe_loader_compatibility(tmp_path, merge):
    path = tmp_path / "skill.yaml"
    path.write_text(
        "x-defaults: &defaults\n  name: merged-skill\n  version: 1.0.0\n"
        "  description: Inherited description\n"
        "x-fallback: &fallback\n  license: MIT\n  version: 2.0.0\n"
        f"<<: {merge}\nversion: 3.0.0\n",
        encoding="utf-8",
    )
    result = load_manifest(path)
    assert result.valid
    assert result.manifest["name"] == "merged-skill"
    assert result.manifest["version"] == "3.0.0"


def test_duplicate_explicit_key_after_merge_still_fails(tmp_path):
    path = tmp_path / "skill.yaml"
    path.write_text(
        "x-defaults: &defaults {name: inherited, version: 1.0.0, description: Example}\n"
        "<<: *defaults\nname: first\nname: second\n",
        encoding="utf-8",
    )
    result = load_manifest(path)
    assert not result.valid
    assert "duplicate key at line 4" in result.errors[0].message


def test_nested_duplicate_inside_yaml_merge_is_rejected(tmp_path):
    path = tmp_path / "skill.yaml"
    path.write_text(
        "x-defaults: &defaults {name: first, name: second, version: 1.0.0, description: Example}\n"
        "<<: *defaults\n",
        encoding="utf-8",
    )
    assert not load_manifest(path).valid


def _deny_scan(monkeypatch, target):
    original = Path.open

    def guarded_open(path, *args, **kwargs):
        if path == target:
            raise PermissionError("synthetic sensitive OS detail")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)


def test_unreadable_file_scan_fails_closed_without_os_details(make_package, monkeypatch):
    root = make_package()
    target = root / "notes.txt"
    target.touch()
    _deny_scan(monkeypatch, target)
    with pytest.raises(SecretScanError) as error:
        scan_files(root, [target])
    assert "notes.txt: cannot scan file" in str(error.value)
    assert "sensitive OS detail" not in str(error.value)


def test_validation_reports_unreadable_scan_file(make_package, monkeypatch):
    root = make_package()
    target = root / "notes.txt"
    target.touch()
    _deny_scan(monkeypatch, target)
    result = load_package(root)
    assert not result.valid
    assert any(error.path == "notes.txt" and error.code == "io" for error in result.errors)


def test_pack_does_not_replace_output_after_scan_failure(make_package, tmp_path, monkeypatch):
    root = make_package()
    target = root / "notes.txt"
    target.touch()
    output = tmp_path / "prior.tar.gz"
    output.write_bytes(b"prior archive")
    _deny_scan(monkeypatch, target)
    with pytest.raises(SecretScanError):
        pack_package(root, output)
    assert output.read_bytes() == b"prior archive"
    assert not list(tmp_path.glob(".prior.tar.gz.*.tmp"))


def test_lint_reports_unreadable_scan_file(make_package, monkeypatch):
    root = make_package()
    package = load_package(root).package
    target = root / "notes.txt"
    target.touch()
    _deny_scan(monkeypatch, target)
    findings = lint_package(package)
    assert any(item["rule"] == "secret-scan" and item["severity"] == "error" for item in findings)


@pytest.mark.parametrize("destination", ["skill.yaml", "SKILL.md", "dist/release.tar.gz"])
def test_archive_output_cannot_overwrite_or_pollute_source(make_package, destination):
    root = make_package()
    before = {path.name: path.read_bytes() for path in root.iterdir()}
    with pytest.raises(ValueError, match="outside the package directory"):
        pack_package(root, root / destination)
    assert {path.name: path.read_bytes() for path in root.iterdir()} == before


def test_output_symlink_cannot_target_source(make_package, tmp_path):
    root = make_package()
    output = tmp_path / "archive.tar.gz"
    output.symlink_to(root / "SKILL.md")
    before = (root / "SKILL.md").read_bytes()
    with pytest.raises(ValueError, match="outside the package directory"):
        pack_package(root, output)
    assert output.is_symlink()
    assert (root / "SKILL.md").read_bytes() == before


def test_cli_source_output_error_is_actionable(make_package, capsys):
    root = make_package()
    assert main(["package", str(root), "--out", str(root / "SKILL.md")]) == 1
    captured = capsys.readouterr()
    assert "outside the package directory" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""
    assert load_package(root).valid


def test_atomic_pack_failure_preserves_previous_archive(make_package, tmp_path, monkeypatch):
    root = make_package()
    output = tmp_path / "release.tar.gz"
    output.write_bytes(b"previous release")

    def fail_write(*args, **kwargs):
        raise OSError("simulated disk failure")

    monkeypatch.setattr(tarfile.TarFile, "addfile", fail_write)
    with pytest.raises(OSError, match="simulated disk failure"):
        pack_package(root, output)
    assert output.read_bytes() == b"previous release"
    assert not list(tmp_path.glob(".release.tar.gz.*.tmp"))


def test_lint_secret_findings_identify_the_affected_file(make_package):
    root = make_package()
    package = load_package(root).package
    (root / "settings.json").write_text(
        json.dumps({"api_" + "key": "opaque-credential-value-0123456789"}), encoding="utf-8"
    )
    findings = lint_package(package)
    assert any(item.get("path") == "settings.json" and item["rule"] == "secret-material" for item in findings)
