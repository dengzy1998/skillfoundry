from copy import deepcopy

import pytest

from skillfoundry.manifest import load_manifest, validate_manifest


def test_full_manifest(manifest):
    before = deepcopy(manifest)
    result = validate_manifest(manifest)
    assert result.valid
    assert result.errors == []
    assert result.manifest == manifest
    assert manifest == before


def test_defaults():
    original = {"name": "minimal", "version": "0.0.0", "description": "Minimal"}
    result = validate_manifest(original)
    assert result.valid
    assert result.manifest["entry"] == "SKILL.md"
    assert result.manifest["license"] == "MIT"
    assert result.manifest["permissions"] == {
        "filesystem": {"read": [], "write": []},
        "network": {"allow": "none"}, "env": [], "commands": [],
    }
    assert result.manifest["inputs"] == result.manifest["outputs"] == {}
    assert set(original) == {"name", "version", "description"}


@pytest.mark.parametrize("value", [None, [], "name", 42, True, {1: "value"}])
def test_root_must_be_object(value):
    result = validate_manifest(value)
    assert not result.valid
    assert result.manifest is None
    assert result.errors[0].path == "skill.yaml"


@pytest.mark.parametrize("key", ["name", "version", "description"])
def test_required_fields(manifest, key):
    del manifest[key]
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path == key and error.code == "required" for error in result.errors)


@pytest.mark.parametrize("key", ["name", "version", "description", "license", "homepage", "repository", "entry"])
@pytest.mark.parametrize("value", [None, "", "  ", 123, True, [], {}])
def test_nonempty_strings(manifest, key, value):
    manifest[key] = value
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path == key for error in result.errors)


@pytest.mark.parametrize("name", ["skill", "my-skill", "skill2", "2-skill", "a-b-c"])
def test_valid_names(manifest, name):
    manifest["name"] = name
    assert validate_manifest(manifest).valid


@pytest.mark.parametrize("name", ["My-skill", "my_skill", "my skill", "-skill", "skill-", "a--b", "skill.name", "技能", "skill\n", "a/b"])
def test_invalid_names(manifest, name):
    manifest["name"] = name
    result = validate_manifest(manifest)
    assert not result.valid
    assert result.manifest is None
    assert [(error.path, error.code) for error in result.errors] == [("name", "format")]


@pytest.mark.parametrize("version", ["0.0.0", "10.20.30", "1.0.0-alpha", "1.0.0-0", "1.0.0-alpha.1", "1.0.0-01a", "1.0.0+001", "1.0.0-rc.1+build.42"])
def test_valid_semver(manifest, version):
    manifest["version"] = version
    assert validate_manifest(manifest).valid


@pytest.mark.parametrize("version", ["1", "1.0", "v1.2.3", "01.2.3", "1.02.3", "1.2.03", "1.2.3-01", "1.2.3-alpha.01", "1.2.3-", "1.2.3+", "1.2.3+a..b", "1.2.3.4", "1.2.3\n"])
def test_invalid_semver(manifest, version):
    manifest["version"] = version
    result = validate_manifest(manifest)
    assert not result.valid
    assert result.manifest is None
    assert [(error.path, error.code) for error in result.errors] == [("version", "format")]


@pytest.mark.parametrize("key", ["authors", "tags"])
@pytest.mark.parametrize("value", [None, "one", {}, [1], [None], [""], ["  "]])
def test_invalid_string_lists(manifest, key, value):
    manifest[key] = value
    assert not validate_manifest(manifest).valid


@pytest.mark.parametrize("key", ["inputs", "outputs"])
@pytest.mark.parametrize("value", [None, [], "object", True, 1, {2: "bad"}])
def test_schemas_must_be_dicts(manifest, key, value):
    manifest[key] = value
    assert not validate_manifest(manifest).valid


@pytest.mark.parametrize("runtime", ["claude-code", "codex", "cursor", "generic"])
def test_runtime_names(manifest, runtime):
    manifest["runtimes"] = [{"name": runtime}]
    assert validate_manifest(manifest).valid


@pytest.mark.parametrize("value", [None, {}, "codex", ["codex"], [{}], [{"name": "unknown"}], [{"name": []}], [{"name": "codex", "min_version": 1}], [{"name": "codex", "min_version": ""}], [{"name": "codex", "min_version": None}]])
def test_invalid_runtimes(manifest, value):
    manifest["runtimes"] = value
    assert not validate_manifest(manifest).valid


@pytest.mark.parametrize("path", ["permissions", "permissions.filesystem", "permissions.network"])
@pytest.mark.parametrize("value", [None, [], "none", 1])
def test_permissions_objects(manifest, path, value):
    keys = path.split(".")
    parent = manifest
    for key in keys[:-1]:
        parent = parent[key]
    parent[keys[-1]] = value
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path == path for error in result.errors)


@pytest.mark.parametrize("path", ["filesystem.read", "filesystem.write", "network.allow", "env", "commands"])
@pytest.mark.parametrize("value", [None, {}, 1, [1], [""], "all"])
def test_invalid_permission_lists(manifest, path, value):
    keys = path.split(".")
    parent = manifest["permissions"]
    for key in keys[:-1]:
        parent = parent[key]
    parent[keys[-1]] = value
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path.startswith("permissions." + path) for error in result.errors)


@pytest.mark.parametrize("allow", ["none", [], ["example.com", "api.example.com"]])
def test_network_permissions(manifest, allow):
    manifest["permissions"]["network"]["allow"] = allow
    result = validate_manifest(manifest)
    assert result.valid
    assert result.manifest["permissions"]["network"]["allow"] == allow


@pytest.mark.parametrize("name", ["Codex", "claude", "claude_code", "cursor ", "python"])
def test_unknown_runtime_names(manifest, name):
    manifest["runtimes"] = [{"name": name}]
    result = validate_manifest(manifest)
    assert not result.valid
    assert result.manifest is None
    assert [(error.path, error.code) for error in result.errors] == [
        ("runtimes[0].name", "choice")
    ]


@pytest.mark.parametrize("permissions", [{}, {"filesystem": {}}, {"network": {}}, {"env": [], "commands": []}])
def test_partial_permissions_defaults(manifest, permissions):
    manifest["permissions"] = permissions
    result = validate_manifest(manifest)
    assert result.valid
    assert result.manifest["permissions"]["network"]["allow"] == "none"
    assert result.manifest["permissions"]["filesystem"]["write"] == []


@pytest.mark.parametrize("entry", ["../SKILL.md", "/SKILL.md", "nested/../../SKILL.md", "C:/SKILL.md", "C:SKILL.md", "..\\SKILL.md", "\\\\server\\file", "x\x00y"])
def test_unsafe_entry_paths(manifest, entry):
    manifest["entry"] = entry
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.code == "path" for error in result.errors)


def test_aggregate_errors(manifest):
    manifest.update(name="INVALID", version="bad", description=None, tags=[1])
    result = validate_manifest(manifest)
    assert {error.path for error in result.errors} == {"name", "version", "description", "tags[0]"}
    assert str(result.errors[0]).startswith("name:")


def test_extensions_preserved(manifest):
    manifest["x-custom"] = {"anything": True}
    assert validate_manifest(manifest).manifest["x-custom"] == {"anything": True}


def test_load_manifest(make_package):
    root = make_package()
    assert load_manifest(root / "skill.yaml").valid


@pytest.mark.parametrize("content", ["name: [", "!!python/object:os.system {}", "name: [unclosed", "a: {[]: bad}"])
def test_yaml_errors(tmp_path, content):
    path = tmp_path / "skill.yaml"
    path.write_text(content)
    result = load_manifest(path)
    assert not result.valid
    assert result.errors[0].code == "yaml"


@pytest.mark.parametrize("content", ["", "null", "[]", "text"])
def test_yaml_invalid_documents(tmp_path, content):
    path = tmp_path / "skill.yaml"
    path.write_text(content)
    assert not load_manifest(path).valid


def test_missing_manifest(tmp_path):
    result = load_manifest(tmp_path / "missing.yaml")
    assert not result.valid
    assert result.errors[0].code == "io"


def test_non_utf8_manifest(tmp_path):
    path = tmp_path / "skill.yaml"
    path.write_bytes(b"\xff\xfe")
    assert load_manifest(path).errors[0].code == "io"


@pytest.mark.parametrize(
    "field, value, code",
    [
        ("homepage", "not a url", "format"),
        ("homepage", "ftp://example.test/project", "format"),
        ("homepage", "https://[invalid-ipv6", "format"),
        ("homepage", "https://example.test:bad-port", "format"),
        ("repository", "https://bad host/repo", "format"),
        ("repository", "https://user:password@example.test/repo", "secret"),
        ("repository", "https:///missing-host", "format"),
    ],
)
def test_metadata_urls_are_absolute_and_credential_free(manifest, field, value, code):
    manifest[field] = value
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path == field and error.code == code for error in result.errors)
    assert "password" not in " ".join(error.message for error in result.errors)


@pytest.mark.parametrize(
    "field, value",
    [
        ("env", ["API-KEY"]),
        ("env", ["$HOME"]),
        ("env", ["two words"]),
        ("commands", ["python3 -m pip"]),
        ("commands", ["/usr/bin/python3"]),
        ("commands", ["git;echo"]),
    ],
)
def test_permission_metadata_uses_atomic_scope_names(manifest, field, value):
    manifest["permissions"][field] = value
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path.startswith(f"permissions.{field}[") for error in result.errors)


@pytest.mark.parametrize("host", ["https://api.example.com", "example.com:443", "example..com", "api.example.com/path"])
def test_network_scopes_must_be_hostnames(manifest, host):
    manifest["permissions"]["network"]["allow"] = [host]
    result = validate_manifest(manifest)
    assert not result.valid
    assert any(error.path == "permissions.network.allow[0]" for error in result.errors)


@pytest.mark.parametrize("host", ["api.example.com", "*.example.org", "localhost"])
def test_network_host_scopes_allow_dns_names_and_subdomain_wildcards(manifest, host):
    manifest["permissions"]["network"]["allow"] = [host]
    assert validate_manifest(manifest).valid


@pytest.mark.parametrize(
    "content, line",
    [
        ("name: first\nname: second\nversion: 1.0.0\ndescription: Duplicate\n", 2),
        ("name: ok\nversion: 1.0.0\ndescription: Duplicate\npermissions:\n  env: []\n  env: [TOKEN]\n", 6),
    ],
)
def test_duplicate_manifest_keys_are_rejected_with_safe_location(tmp_path, content, line):
    path = tmp_path / "skill.yaml"
    path.write_text(content, encoding="utf-8")

    result = load_manifest(path)

    assert not result.valid
    assert result.errors[0].code == "yaml"
    assert "duplicate key" in result.errors[0].message
    assert f"line {line}" in result.errors[0].message
    assert "first" not in result.errors[0].message and "second" not in result.errors[0].message


def test_yaml_syntax_error_does_not_echo_source_text(tmp_path):
    path = tmp_path / "skill.yaml"
    canary = "sample-value-that-must-not-appear-in-yaml-errors"
    path.write_text(f"name: [\ndescription: {canary}\n", encoding="utf-8")

    result = load_manifest(path)

    assert not result.valid
    assert "line " in result.errors[0].message
    assert canary not in result.errors[0].message
