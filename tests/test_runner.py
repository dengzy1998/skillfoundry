import json
import os
import subprocess
import time

import pytest
import yaml

from skillfoundry.package import load_package
from skillfoundry.runner import run_conformance, validate_schema


def _package(make_package):
    root = make_package()
    (root / "tests").mkdir()
    (root / "tools").mkdir()
    result = load_package(root)
    assert result.valid
    return root, result.package


def _cases(root, cases):
    (root / "tests" / "conformance.yaml").write_text(yaml.safe_dump(cases), encoding="utf-8")


def test_passing_case_runs_python_tool(make_package):
    root, package = _package(make_package)
    (root / "tools" / "run.py").write_text(
        "import json, sys\ndata=json.load(sys.stdin)\nprint(json.dumps({'answer': data['value'] + 1}))\n", encoding="utf-8"
    )
    _cases(root, [{"id": "pass", "run": "tools/run.py", "input": {"value": 4}, "expect": {"output_contains": ["answer", "5"], "exit_code": 0}}])
    result = run_conformance(package)
    assert result["passed"] == 1 and result["failed"] == 0
    assert result["cases"][0]["passed"]


def test_output_schema_failure(make_package):
    root, package = _package(make_package)
    package.manifest["outputs"] = {"type": "object", "required": ["ok"], "properties": {"ok": {"type": "boolean"}}}
    (root / "tools" / "run.py").write_text("print('{\"ok\": \"yes\"}')\n", encoding="utf-8")
    _cases(root, [{"id": "bad-schema", "run": "tools/run.py", "expect": {"output_matches_schema": True}}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "output schema" in result["cases"][0]["failures"][0]


def test_recorded_fixture_output(make_package):
    root, package = _package(make_package)
    fixture = root / "fixtures" / "recorded"
    fixture.mkdir(parents=True)
    (fixture / "tool-output.json").write_text('{"recorded": true}', encoding="utf-8")
    _cases(root, [{"id": "recorded", "fixture": "recorded", "recorded": True, "expect": {"output_contains": ["recorded"]}}])
    result = run_conformance(package)
    assert result["passed"] == 1


def test_forbidden_path_is_reported(make_package):
    root, package = _package(make_package)
    (root / "tools" / "run.py").write_text("open('secret.txt', 'w').write('x')\n", encoding="utf-8")
    _cases(root, [{"id": "forbidden", "run": "tools/run.py", "expect": {"forbidden_paths_touched": ["secret.txt"]}}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert any("forbidden path" in f for f in result["cases"][0]["failures"])


def test_max_files_changed_is_enforced(make_package):
    root, package = _package(make_package)
    (root / "tools" / "run.py").write_text("open('one', 'w').write('1')\nopen('two', 'w').write('2')\n", encoding="utf-8")
    _cases(root, [{"id": "max", "run": "tools/run.py", "expect": {"max_files_changed": 1}}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert any("maximum is 1" in f for f in result["cases"][0]["failures"])


def test_exit_code_mismatch_is_reported(make_package):
    root, package = _package(make_package)
    (root / "tools" / "run.py").write_text("raise SystemExit(2)\n", encoding="utf-8")
    _cases(root, [{"id": "exit", "run": "tools/run.py", "expect": {"exit_code": 0}}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert any("exit code 2" in f for f in result["cases"][0]["failures"])


def test_missing_conformance_file_is_empty(make_package):
    root = make_package()
    package = load_package(root).package
    assert run_conformance(package) == {"cases": [], "passed": 0, "failed": 0}


def test_schema_subset():
    schema = {"type": "array", "items": {"type": "integer", "minimum": 1, "maximum": 3}, "minLength": 1}
    assert validate_schema([1, 2], schema)[0]
    assert not validate_schema([0], schema)[0]


@pytest.mark.parametrize("field", ["run", "fixture"])
@pytest.mark.parametrize("path", ["../outside", "/tmp/outside", "nested/../../outside", "C:/outside", "..\\outside"])
def test_case_paths_cannot_escape(make_package, field, path):
    root, package = _package(make_package)
    _cases(root, [{field: path}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "path" in result["cases"][0]["failures"][0]


def test_absolute_run_inside_package_is_rejected(make_package):
    root, package = _package(make_package)
    script = root / "tools" / "run.py"
    script.write_text("raise RuntimeError('must not execute original')")
    _cases(root, [{"run": str(script)}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "unsafe package path" in result["cases"][0]["failures"][0]


@pytest.mark.parametrize("relative", ["tools/run.py", "fixtures/sample", "fixtures/sample/tool-output.json", "tests/conformance.yaml"])
def test_runner_rejects_source_symlink_escapes(make_package, tmp_path, relative):
    root, package = _package(make_package)
    _cases(root, [{"run": "tools/run.py", "fixture": "sample", "recorded": True}])
    external = tmp_path / "outside"
    external.write_text("[]")
    link = root / relative
    link.parent.mkdir(parents=True, exist_ok=True)
    link.unlink(missing_ok=True)
    link.symlink_to(external)
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "inside" in result["cases"][0]["failures"][0]


@pytest.mark.parametrize("assertion", ["files_exist", "files_match_schema"])
@pytest.mark.parametrize("path", ["../outside", "/etc/passwd"])
def test_expectation_paths_cannot_escape(make_package, assertion, path):
    root, package = _package(make_package)
    expect = {assertion: [path] if assertion == "files_exist" else {path: {}}}
    _cases(root, [{"expect": expect}])
    assert run_conformance(package)["failed"] == 1


def test_runner_does_not_read_created_external_symlinks(make_package, tmp_path):
    root, package = _package(make_package)
    secret = tmp_path / "secret"
    secret.write_text("sensitive")
    (root / "tools" / "run.py").write_text(
        f"from pathlib import Path\nPath('leak').symlink_to({str(secret)!r})\n"
    )
    _cases(root, [{"run": "tools/run.py", "expect": {"output_contains": ["sensitive"]}}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "inside" in result["cases"][0]["failures"][0]


def test_internal_symlinks_are_copied_and_run_in_temporary_cwd(make_package):
    root, package = _package(make_package)
    (root / "tools" / "actual.py").write_text("from pathlib import Path\nPath('created').write_text('ok')\n")
    (root / "tools" / "run.py").symlink_to(root / "tools" / "actual.py")
    _cases(root, [{"run": "tools/run.py", "expect": {"files_exist": ["created"], "exit_code": 0}}])
    assert run_conformance(package)["passed"] == 1
    assert not (root / "created").exists()


def test_fixture_symlink_cannot_leave_fixtures_directory(make_package):
    root, package = _package(make_package)
    (root / "fixtures").mkdir()
    (root / "fixtures" / "sample").symlink_to("../tools", target_is_directory=True)
    _cases(root, [{"fixture": "sample"}])
    assert run_conformance(package)["failed"] == 1


def test_copy_rejects_directory_symlink_cycles(make_package):
    root, package = _package(make_package)
    (root / "tools" / "loop").symlink_to("..", target_is_directory=True)
    _cases(root, [{"input": {}}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "unsafe copy path" in result["cases"][0]["failures"][0]


def test_runner_scrubs_environment_and_preserves_declared_names(make_package, monkeypatch):
    root, package = _package(make_package)
    monkeypatch.setenv("UNDECLARED_SECRET", "must-not-leak")
    monkeypatch.setenv("EXAMPLE_MODE", "declared-value")
    (root / "tools" / "run.py").write_text("import os, json\nprint(json.dumps(dict(os.environ)))")
    _cases(root, [{"run": "tools/run.py", "expect": {
        "output_contains": ["declared-value", "PATH"], "output_not_contains": ["UNDECLARED_SECRET", "must-not-leak"],
    }}])
    assert run_conformance(package)["passed"] == 1


@pytest.mark.skipif(os.name != "posix", reason="process groups require POSIX")
def test_timeout_kills_descendants(make_package, tmp_path, monkeypatch):
    root, package = _package(make_package)
    marker = tmp_path / "surviving-child"
    child = f"import time; from pathlib import Path; time.sleep(0.6); Path({str(marker)!r}).touch()"
    (root / "tools" / "run.py").write_text(
        f"import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', {child!r}])\ntime.sleep(10)\n"
    )
    communicate = subprocess.Popen.communicate

    def short_timeout(self, *args, **kwargs):
        if kwargs.get("timeout") is not None:
            kwargs["timeout"] = 0.2
        return communicate(self, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "communicate", short_timeout)
    _cases(root, [{"run": "tools/run.py"}])
    result = run_conformance(package)
    assert result["failed"] == 1
    assert "timed out" in result["cases"][0]["failures"][0]
    time.sleep(0.7)
    assert not marker.exists()


@pytest.mark.parametrize("value, allowed", [(True, 1), (False, 0), ([True], [1]), ({"x": False}, {"x": 0})])
def test_enum_does_not_confuse_booleans_and_numbers(value, allowed):
    assert not validate_schema(value, {"enum": [allowed]})[0]
    assert not validate_schema(allowed, {"enum": [value]})[0]
    assert validate_schema(value, {"enum": [value]})[0]


@pytest.mark.parametrize("typ", ["integer", "number"])
@pytest.mark.parametrize("value", [True, False])
def test_numeric_types_reject_booleans(typ, value):
    assert not validate_schema(value, {"type": typ})[0]


def test_additional_properties_schema_is_enforced():
    schema = {"properties": {"known": {"type": "boolean"}}, "additionalProperties": {"type": "integer"}}
    assert validate_schema({"known": True, "extra": 2}, schema)[0]
    assert not validate_schema({"extra": True}, schema)[0]

