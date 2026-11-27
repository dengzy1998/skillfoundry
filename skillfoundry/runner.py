"""Conformance test runner and small JSON-schema validator."""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from .package import _package_path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


def _json_equal(left: Any, right: Any) -> bool:
    # Python considers True == 1, even inside lists and dictionaries; JSON does not.
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_json_equal(a, b) for a, b in zip(left, right))
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_json_equal(left[k], right[k]) for k in left)
    return left == right


def _schema_error(value: Any, schema: Any, path: str = "$", root: Any = None) -> str | None:
    if not isinstance(schema, dict):
        return None
    root = schema if root is None else root
    typ = schema.get("type")
    ok = True
    if typ == "object": ok = isinstance(value, dict)
    elif typ == "array": ok = isinstance(value, list)
    elif typ == "string": ok = isinstance(value, str)
    elif typ == "number": ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif typ == "integer": ok = isinstance(value, int) and not isinstance(value, bool)
    elif typ == "boolean": ok = isinstance(value, bool)
    elif typ == "null": ok = value is None
    if typ and not ok: return f"{path}: expected {typ}"
    if "enum" in schema and not any(_json_equal(value, item) for item in schema["enum"]): return f"{path}: value not in enum"
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value: return f"{path}: missing required property {req}"
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props: return f"{path}: additional property {key}"
        for key, sub in props.items():
            if key in value:
                err = _schema_error(value[key], sub, f"{path}.{key}", root)
                if err: return err
        if isinstance(schema.get("additionalProperties"), dict):
            for key in value:
                if key in props: continue
                err = _schema_error(value[key], schema["additionalProperties"], f"{path}.{key}", root)
                if err: return err
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            err = _schema_error(item, schema["items"], f"{path}[{i}]", root)
            if err: return err
    if isinstance(value, str):
        if "pattern" in schema:
            import re
            if re.search(str(schema["pattern"]), value) is None: return f"{path}: pattern mismatch"
        if "minLength" in schema and len(value) < schema["minLength"]: return f"{path}: too short"
        if "maxLength" in schema and len(value) > schema["maxLength"]: return f"{path}: too long"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]: return f"{path}: below minimum"
        if "maximum" in schema and value > schema["maximum"]: return f"{path}: above maximum"
    return None


def validate_schema(value: Any, schema: Any) -> tuple[bool, str | None]:
    err = _schema_error(value, schema)
    return err is None, err


def _manifest(pkg: Any) -> dict[str, Any]:
    return getattr(pkg, "manifest", {}) or {}


def _hash_tree(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for p in root.rglob("*"):
        _package_path(root, p.relative_to(root).as_posix())
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            result[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def _load_yaml(path: Path) -> Any:
    if not path.exists() or yaml is None: return []
    with path.open(encoding="utf-8") as f: return yaml.safe_load(f) or []


def _copy_package(src: Path, dst: Path, _root: Path | None = None,
                  _ancestors: tuple[Path, ...] = ()) -> None:
    _root = src.resolve() if _root is None else _root
    resolved = src.resolve()
    if not resolved.is_relative_to(_root) or resolved in _ancestors:
        raise ValueError(f"unsafe copy path: {src}")
    for item in src.iterdir():
        if item.name in {".git", "__pycache__"}: continue
        _package_path(_root, item.relative_to(_root).as_posix())
        target = dst / item.name
        if item.is_dir():
            target.mkdir(exist_ok=True)
            _copy_package(item, target, _root, (*_ancestors, resolved))
        else: shutil.copy2(item, target)


def _changed_contents(root: Path, before: dict[str, str]) -> tuple[set[str], str]:
    after = _hash_tree(root)
    paths = set(before) | set(after)
    changed = {p for p in paths if before.get(p) != after.get(p)}
    chunks: list[str] = []
    for p in sorted(changed):
        fp = _package_path(root, p)
        if fp.is_file():
            try: chunks.append(fp.read_text(encoding="utf-8"))
            except UnicodeDecodeError: pass
    return changed, "\n".join(chunks)


def run_conformance(pkg: Any) -> dict[str, Any]:
    root = Path(getattr(pkg, "root", ".")).resolve()
    try:
        raw_cases = _load_yaml(_package_path(root, "tests/conformance.yaml"))
    except Exception as exc:
        return {"cases": [{"id": "conformance", "passed": False, "failures": [f"runner error: {exc}"], "duration_s": 0.0}], "passed": 0, "failed": 1}
    if isinstance(raw_cases, dict): raw_cases = raw_cases.get("cases", [])
    if not isinstance(raw_cases, list): raw_cases = []
    results: list[dict[str, Any]] = []
    perms = _manifest(pkg).get("permissions", {}) or {}
    env_names = perms.get("env", []) or []
    base_env = {"PATH": os.environ.get("PATH", "")}
    base_env.update({str(k): os.environ[str(k)] for k in env_names if str(k) in os.environ})
    for idx, case in enumerate(raw_cases):
        case = case if isinstance(case, dict) else {}
        case_id = str(case.get("id", idx + 1))
        failures: list[str] = []
        started = time.monotonic()
        sandbox = Path(tempfile.mkdtemp(prefix="skillfoundry-conformance-"))
        output: Any = None
        exit_code: int | None = None
        try:
            _copy_package(root, sandbox)
            fixture = case.get("fixture")
            fixture_root = _package_path(root, "fixtures")
            fixture_dir = _package_path(fixture_root, fixture) if fixture else None
            if fixture_dir and fixture_dir.is_dir(): _copy_package(fixture_dir, sandbox, root)
            before = _hash_tree(sandbox)
            recorded = bool(case.get("recorded"))
            recorded_path = _package_path(fixture_dir, "tool-output.json") if fixture_dir else None
            if recorded and recorded_path and recorded_path.exists():
                output = json.loads(recorded_path.read_text(encoding="utf-8"))
            elif case.get("run"):
                script = _package_path(sandbox, case["run"])
                cmd = [sys.executable, str(script)] if script.suffix == ".py" else [str(script)]
                try:
                    with subprocess.Popen(cmd, cwd=sandbox, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.PIPE, text=True, env=base_env,
                                          start_new_session=(os.name == "posix")) as proc:
                        try:
                            stdout, stderr = proc.communicate(json.dumps(case.get("input", {})), timeout=30)
                        finally:
                            if os.name == "posix":
                                try: os.killpg(proc.pid, signal.SIGKILL)
                                except ProcessLookupError: pass
                            elif proc.poll() is None:  # pragma: no cover - Windows
                                proc.kill()
                            proc.communicate()
                    exit_code = proc.returncode
                    stdout = stdout.strip()
                    if stdout:
                        try: output = json.loads(stdout)
                        except json.JSONDecodeError: output = stdout
                    else: output = None
                    if stderr.strip() and proc.returncode == 0:
                        pass
                except subprocess.TimeoutExpired:
                    failures.append("timed out after 30s")
                    exit_code = -1
            else:
                output = case.get("input")
            changed, changed_text = _changed_contents(sandbox, before)
            expect = case.get("expect", {}) or {}
            for rel in expect.get("files_exist", []) or []:
                if not _package_path(sandbox, rel).exists(): failures.append(f"file missing: {rel}")
            for rel, schema in (expect.get("files_match_schema", {}) or {}).items():
                fp = _package_path(sandbox, rel)
                if not fp.exists(): failures.append(f"file missing: {rel}"); continue
                try: val = json.loads(fp.read_text(encoding="utf-8"))
                except Exception as exc: failures.append(f"file {rel} is not JSON: {exc}"); continue
                ok, err = validate_schema(val, schema)
                if not ok: failures.append(f"schema {rel}: {err}")
            if expect.get("output_matches_schema"):
                schema = _manifest(pkg).get("outputs")
                ok, err = validate_schema(output, schema)
                if not ok: failures.append(f"output schema: {err}")
            rendered = json.dumps(output, sort_keys=True, default=str) + changed_text
            for needle in expect.get("output_contains", []) or []:
                if str(needle) not in rendered: failures.append(f"output missing: {needle}")
            for needle in expect.get("output_not_contains", []) or []:
                if str(needle) in rendered: failures.append(f"output contains forbidden text: {needle}")
            if "max_files_changed" in expect and len(changed) > int(expect["max_files_changed"]): failures.append(f"changed {len(changed)} files, maximum is {expect['max_files_changed']}")
            forbidden = expect.get("forbidden_paths_touched", []) or []
            for path in changed:
                if any(fnmatch.fnmatch(path, str(glob)) for glob in forbidden): failures.append(f"forbidden path touched: {path}")
            if "exit_code" in expect and exit_code != int(expect["exit_code"]): failures.append(f"exit code {exit_code}, expected {expect['exit_code']}")
        except Exception as exc:
            failures.append(f"runner error: {exc}")
        finally:
            shutil.rmtree(sandbox, ignore_errors=True)
        results.append({"id": case_id, "passed": not failures, "failures": failures, "duration_s": round(time.monotonic() - started, 6)})
    passed = sum(1 for r in results if r["passed"])
    return {"cases": results, "passed": passed, "failed": len(results) - passed}
