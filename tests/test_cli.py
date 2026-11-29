import subprocess
import sys
import re
import tarfile

import pytest
import yaml

from skillfoundry.cli import main


def test_validate(make_package, capsys):
    assert main(["validate", str(make_package())]) == 0
    captured = capsys.readouterr()
    assert "Valid package: example-skill 1.2.3" in captured.out
    assert not captured.err


@pytest.mark.parametrize("missing", ["skill.yaml", "SKILL.md"])
def test_validate_missing_package_file(make_package, capsys, missing):
    root = make_package()
    (root / missing).unlink()
    assert main(["validate", str(root)]) != 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error:" in captured.err
    assert ("skill.yaml" if missing == "skill.yaml" else "entry:") in captured.err


@pytest.mark.parametrize("allow", ["none", [], ["api.example.com", "example.org"]])
def test_inspect_network_allow(make_package, manifest, capsys, allow):
    manifest["permissions"]["network"]["allow"] = allow
    root = make_package(manifest)
    assert main(["inspect", str(root)]) == 0
    captured = capsys.readouterr()
    assert manifest["name"] in captured.out
    expected = ", ".join(allow) if isinstance(allow, list) and allow else "none"
    assert f"Network allow: {expected}\n" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize("command", ["validate", "inspect"])
def test_invalid_manifest(make_package, manifest, capsys, command):
    manifest.update(name="BAD", version="bad")
    assert main([command, str(make_package(manifest))]) == 1
    captured = capsys.readouterr()
    assert "name:" in captured.err
    assert "version:" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


@pytest.mark.parametrize("command", ["validate", "inspect"])
def test_missing_package(tmp_path, capsys, command):
    assert main([command, str(tmp_path / "missing")]) == 1
    assert "directory" in capsys.readouterr().err


def test_inspect_permissions_and_cases(make_package, capsys):
    root = make_package()
    (root / "tests").mkdir()
    (root / "tests" / "conformance.yaml").write_text(yaml.safe_dump([
        {"id": "first", "description": "One"}, {"id": "second", "description": "Two"},
    ]))
    assert main(["inspect", str(root)]) == 0
    output = capsys.readouterr().out
    for expected in ["example-skill 1.2.3", "An example skill.", "License: MIT", "Entry: SKILL.md", "codex >= 1.0", "fixtures/**", "output/**", "example.com", "EXAMPLE_MODE", "python3", "coding", "Conformance tests: 2"]:
        assert expected in output


def test_inspect_minimal(make_package, capsys):
    root = make_package({"name": "minimal", "version": "0.1.0", "description": "Minimal"})
    assert main(["inspect", str(root)]) == 0
    output = capsys.readouterr().out
    assert "Conformance tests: 0" in output
    assert "Network allow: none" in output
    assert "Filesystem write: none" in output
    assert "Runtimes: none" in output


@pytest.mark.parametrize("content", ["[", "cases: []", "", "null", "one", "123"])
def test_inspect_malformed_cases(make_package, capsys, content):
    root = make_package()
    (root / "tests").mkdir()
    (root / "tests" / "conformance.yaml").write_text(content)
    assert main(["inspect", str(root)]) == 1
    assert "tests/conformance.yaml:" in capsys.readouterr().err


def test_inspect_empty_case_list(make_package, capsys):
    root = make_package()
    (root / "tests").mkdir()
    (root / "tests" / "conformance.yaml").write_text("[]")
    assert main(["inspect", str(root)]) == 0
    assert "Conformance tests: 0" in capsys.readouterr().out


def test_inspect_conformance_symlink_escape(make_package, tmp_path, capsys):
    root = make_package()
    (root / "tests").mkdir()
    external = tmp_path / "external.yaml"
    external.write_text("[]")
    (root / "tests" / "conformance.yaml").symlink_to(external)
    assert main(["inspect", str(root)]) == 1
    assert "inside the package" in capsys.readouterr().err


def test_doctor(capsys):
    assert main(["doctor"]) == 0
    output = capsys.readouterr().out
    assert "Python:" in output
    assert "PyYAML: available" in output
    assert "pytest: available" in output


@pytest.mark.parametrize("missing, status", [("pytest", 0), ("yaml", 1)])
def test_doctor_missing_dependency(monkeypatch, capsys, missing, status):
    monkeypatch.setattr("skillfoundry.cli.importlib.util.find_spec", lambda name: None if name == missing else object())
    assert main(["doctor"]) == status
    assert "missing" in capsys.readouterr().out


def test_doctor_old_python(monkeypatch, capsys):
    monkeypatch.setattr(sys, "version_info", (3, 9, 0))
    assert main(["doctor"]) == 1
    assert "requires >=3.10" in capsys.readouterr().out


@pytest.mark.parametrize("args", [[], ["unknown"], ["validate"], ["inspect"]])
def test_usage_errors(args):
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "skillfoundry 0.4.0" in capsys.readouterr().out


def test_permissions_cli_lists_and_checks(capsys):
    assert main(["permissions", "list"]) == 0
    listed = capsys.readouterr().out
    assert "read-only-analyst" in listed and "admin" in listed
    assert main(["permissions", "check", "contributor", "filesystem.write", "workspace/output/a.json"]) == 0
    assert capsys.readouterr().out == "allowed\n"
    assert main(["permissions", "check", "contributor", "filesystem.write", "workspace/src/a.py"]) == 1
    assert capsys.readouterr().out == "denied\n"


@pytest.mark.parametrize("command", ["validate", "inspect"])
def test_subprocess_success(make_package, command):
    root = make_package()
    result = subprocess.run([sys.executable, "-m", "skillfoundry.cli", command, str(root)], capture_output=True, text=True)
    assert result.returncode == 0
    assert "example-skill" in result.stdout
    assert result.stderr == ""


def test_subprocess_failure(make_package):
    root = make_package(entry=False)
    result = subprocess.run([sys.executable, "-m", "skillfoundry.cli", "validate", str(root)], capture_output=True, text=True)
    assert result.returncode == 1
    assert "entry:" in result.stderr
    assert not result.stdout


def test_subprocess_doctor_without_site_packages():
    # Doctor must still run when PyYAML is unavailable to the interpreter.
    result = subprocess.run([sys.executable, "-S", "-m", "skillfoundry.cli", "doctor"], capture_output=True, text=True)
    assert result.returncode == 1
    assert "PyYAML: missing" in result.stdout
    assert "Traceback" not in result.stderr


def test_package_command_and_pack_alias_produce_the_same_archive(make_package, tmp_path, capsys):
    root = make_package()
    package_path = tmp_path / "one.tar.gz"
    alias_path = tmp_path / "two.tar.gz"

    assert main(["package", str(root), "--out", str(package_path)]) == 0
    package_output = capsys.readouterr().out
    assert "Packaged example-skill 1.2.3" in package_output
    first_hash = re.search(r"sha256: ([0-9a-f]{64})", package_output).group(1)
    assert main(["pack", str(root), "--out", str(alias_path)]) == 0
    alias_output = capsys.readouterr().out
    second_hash = re.search(r"sha256: ([0-9a-f]{64})", alias_output).group(1)

    assert first_hash == second_hash
    assert package_path.read_bytes() == alias_path.read_bytes()
    with tarfile.open(package_path, "r:gz") as archive:
        assert "example-skill/skill.yaml" in archive.getnames()


def test_validate_reports_instruction_completeness_as_warning(make_package, capsys):
    root = make_package()
    (root / "SKILL.md").write_text("Use the supplied input.\n", encoding="utf-8")

    assert main(["validate", str(root)]) == 0

    captured = capsys.readouterr()
    assert "Valid package: example-skill 1.2.3" in captured.out
    assert "warning: entry: start the instruction file" in captured.err


def test_validate_duplicate_metadata_error_is_actionable_and_relative(make_package, capsys):
    root = make_package()
    (root / "skill.yaml").write_text(
        "name: example-skill\nname: shadowed\nversion: 1.2.3\ndescription: Example\n",
        encoding="utf-8",
    )

    assert main(["validate", str(root)]) == 1

    captured = capsys.readouterr()
    assert "skill.yaml: duplicate key at line 2" in captured.err
    assert "shadowed" not in captured.err
    assert captured.out == ""


def test_validate_secret_error_redacts_the_value(make_package, capsys):
    root = make_package()
    canary = "secret-value-that-must-not-be-echoed-2026"
    (root / "README.md").write_text(f"API_TOKEN=\"{canary}\"\n", encoding="utf-8")

    assert main(["validate", str(root)]) == 1

    error = capsys.readouterr().err
    assert "README.md" in error and "credential assignment" in error
    assert canary not in error


def test_inspect_displays_author_metadata(make_package, manifest, capsys):
    manifest["authors"] = ["Example Author", "Second Author"]
    root = make_package(manifest)
    assert main(["inspect", str(root)]) == 0
    output = capsys.readouterr().out
    assert "Authors: Example Author, Second Author" in output


def test_package_command_refuses_secret_before_creating_output(make_package, tmp_path, capsys):
    root = make_package()
    canary = "secret-value-that-must-not-be-echoed-2026"
    (root / "README.md").write_text(f"PASSWORD=\"{canary}\"\n", encoding="utf-8")
    output = tmp_path / "package.tar.gz"

    assert main(["package", str(root), "--out", str(output)]) == 1

    captured = capsys.readouterr()
    assert "README.md" in captured.err
    assert canary not in captured.err
    assert not output.exists()


def test_package_io_failure_is_human_readable_and_atomic(make_package, tmp_path, capsys):
    root = make_package()
    output_directory = tmp_path / "output.tar.gz"
    output_directory.mkdir()

    assert main(["package", str(root), "--out", str(output_directory)]) == 1

    captured = capsys.readouterr()
    assert "package archive was not written" in captured.err
    assert "Traceback" not in captured.err
    assert output_directory.is_dir()
    assert not list(tmp_path.glob(".output.tar.gz.*.tmp"))
