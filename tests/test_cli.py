import subprocess
import sys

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
    assert "skillfoundry 0.2.0" in capsys.readouterr().out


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
