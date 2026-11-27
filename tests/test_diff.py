import json
import shutil

import pytest
import yaml

from skillfoundry.cli import main
from skillfoundry.diff import diff_packages, format_diff
from skillfoundry.package import load_package


def _variants(tmp_path, base, mutate_old=None, mutate_new=None):
    roots = []
    for name, mutate in (("old", mutate_old), ("new", mutate_new)):
        root = tmp_path / name
        shutil.copytree(base, root)
        manifest_path = root / "skill.yaml"
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        if mutate is not None:
            mutate(manifest, root)
        manifest_path.write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        roots.append(root)
    return roots


def _package(root):
    result = load_package(root)
    assert result.valid, result.errors
    assert result.package is not None
    return result.package


def _diff(roots):
    return diff_packages(_package(roots[0]), _package(roots[1]))


def _write_cases(root, cases):
    tests = root / "tests"
    tests.mkdir(exist_ok=True)
    (tests / "conformance.yaml").write_text(yaml.safe_dump(cases, sort_keys=False), encoding="utf-8")


def test_identical_packages_have_no_differences(make_package, tmp_path, capsys):
    roots = _variants(tmp_path, make_package())

    result = _diff(roots)

    assert result["changed"] is False
    assert set(result) == {
        "name", "version", "metadata", "runtimes", "tags", "permissions",
        "contract", "conformance", "files", "changed", "summary",
    }
    assert format_diff(result) == "No differences.\n"
    assert main(["diff", str(roots[0]), str(roots[1])]) == 0
    assert capsys.readouterr().out == "No differences.\n"


def test_version_bump_only(make_package, tmp_path):
    roots = _variants(
        tmp_path,
        make_package(),
        mutate_new=lambda manifest, root: manifest.update(version="1.2.4"),
    )

    result = _diff(roots)

    assert result["changed"] is True
    assert result["version"] == {"old": "1.2.3", "new": "1.2.4", "changed": True}
    assert result["metadata"] == []
    assert result["files"] == {"added": [], "removed": []}


def test_permission_widening_network_host_and_cli_json(make_package, tmp_path, capsys):
    def add_host(manifest, root):
        manifest["permissions"]["network"]["allow"].append("api.example.com")

    roots = _variants(tmp_path, make_package(), mutate_new=add_host)

    result = _diff(roots)
    assert result["permissions"]["network_allow"] == {
        "added": ["api.example.com"], "removed": [],
    }
    assert result["permissions"]["widened"] is True
    assert result["permissions"]["narrowed"] is False
    assert main(["diff", str(roots[0]), str(roots[1])]) == 1
    assert "network allow: + api.example.com" in capsys.readouterr().out

    assert main(["diff", str(roots[0]), str(roots[1]), "--json"]) == 1
    output = capsys.readouterr().out
    parsed = json.loads(output)
    assert parsed["permissions"]["widened"] is True
    assert parsed["summary"].startswith("example-skill 1.2.3 -> example-skill 1.2.3:")


def test_permission_narrowing_env_variable(make_package, tmp_path):
    def remove_env(manifest, root):
        manifest["permissions"]["env"].remove("EXAMPLE_MODE")

    result = _diff(_variants(tmp_path, make_package(), mutate_new=remove_env))

    assert result["permissions"]["env"] == {"added": [], "removed": ["EXAMPLE_MODE"]}
    assert result["permissions"]["narrowed"] is True
    assert result["permissions"]["widened"] is False


def test_filesystem_read_glob_is_reported(make_package, tmp_path):
    def add_read(manifest, root):
        manifest["permissions"]["filesystem"]["read"].append("data/**/*.csv")

    result = _diff(_variants(tmp_path, make_package(), mutate_new=add_read))

    assert result["permissions"]["filesystem_read"] == {
        "added": ["data/**/*.csv"], "removed": [],
    }
    assert result["permissions"]["widened"] is True


def test_contract_tracks_added_required_removed_and_type_changed(make_package, tmp_path):
    def update_contract(manifest, root):
        manifest["inputs"]["properties"]["text"]["type"] = "integer"
        manifest["inputs"]["properties"]["count"] = {"type": "number"}
        manifest["inputs"]["required"] = ["count"]

    result = _diff(_variants(tmp_path, make_package(), mutate_new=update_contract))

    assert result["contract"]["inputs"] == {
        "added_properties": ["count"],
        "removed_properties": [],
        "required_added": ["count"],
        "required_removed": [],
        "type_changes": [{"property": "text", "old": "string", "new": "integer"}],
    }
    assert result["changed"] is True


def test_contract_tracks_required_removals(make_package, tmp_path):
    def remove_required(manifest, root):
        manifest["inputs"]["required"] = ["optional"]

    roots = _variants(
        tmp_path,
        make_package(),
        mutate_old=lambda manifest, root: manifest["inputs"].update(required=["text"]),
        mutate_new=remove_required,
    )

    assert _diff(roots)["contract"]["inputs"]["required_removed"] == ["text"]


def test_conformance_added_removed_and_changed_cases(make_package, tmp_path):
    def old_cases(manifest, root):
        _write_cases(root, [
            {"id": "keep", "expect": {"ok": True}},
            {"id": "remove", "expect": {"ok": True}},
        ])

    def new_cases(manifest, root):
        _write_cases(root, {"cases": [
            {"id": "keep", "expect": {"ok": False}},
            {"id": "add", "expect": {"ok": True}},
        ]})

    result = _diff(_variants(tmp_path, make_package(), old_cases, new_cases))

    assert result["conformance"] == {
        "added_cases": ["add"],
        "removed_cases": ["remove"],
        "changed_cases": ["keep"],
    }


def test_conformance_json_equality_distinguishes_boolean_and_integer(make_package, tmp_path):
    roots = _variants(
        tmp_path,
        make_package(),
        mutate_old=lambda manifest, root: _write_cases(root, [{"id": "case", "expect": {"value": True}}]),
        mutate_new=lambda manifest, root: _write_cases(root, [{"id": "case", "expect": {"value": 1}}]),
    )

    assert _diff(roots)["conformance"]["changed_cases"] == ["case"]


def test_files_added_and_removed(make_package, tmp_path):
    def old_tool(manifest, root):
        tools = root / "tools"
        tools.mkdir()
        (tools / "old.py").write_text("old\n", encoding="utf-8")

    def new_tool(manifest, root):
        tools = root / "tools"
        tools.mkdir()
        (tools / "new.py").write_text("new\n", encoding="utf-8")

    result = _diff(_variants(tmp_path, make_package(), old_tool, new_tool))

    assert result["files"] == {"added": ["tools/new.py"], "removed": ["tools/old.py"]}


def test_generated_and_repository_files_are_excluded(make_package, tmp_path):
    def add_generated(manifest, root):
        (root / ".git").mkdir()
        (root / ".git" / "ignored").write_text("x", encoding="utf-8")
        (root / "__pycache__").mkdir()
        (root / "__pycache__" / "ignored.py").write_text("x", encoding="utf-8")
        (root / "ignored.pyc").write_bytes(b"x")

    result = _diff(_variants(tmp_path, make_package(), mutate_new=add_generated))

    assert result["files"] == {"added": [], "removed": []}
    assert result["changed"] is False


def test_tags_and_runtimes_added_and_removed(make_package, tmp_path):
    def update(manifest, root):
        manifest["tags"] = ["data", "research"]
        manifest["runtimes"] = [{"name": "generic"}]

    result = _diff(_variants(tmp_path, make_package(), mutate_new=update))

    assert result["tags"] == {"added": ["data", "research"], "removed": ["coding"]}
    assert result["runtimes"] == {"added": ["generic"], "removed": ["codex"]}


def test_runtime_min_version_is_compared_by_name(make_package, tmp_path):
    def update(manifest, root):
        manifest["runtimes"] = [{"name": "codex", "min_version": "2.0"}]

    result = _diff(_variants(tmp_path, make_package(), mutate_new=update))

    assert result["runtimes"] == {"added": [], "removed": []}
    assert result["changed"] is False


def test_invalid_package_path_reports_error(make_package, tmp_path, capsys):
    root = make_package()

    assert main(["diff", str(root), str(tmp_path / "missing")]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error:" in captured.err
    assert "directory" in captured.err


def test_network_none_and_empty_list_are_equal(make_package, tmp_path):
    def allow_none(manifest, root):
        manifest["permissions"]["network"]["allow"] = "none"

    def allow_empty(manifest, root):
        manifest["permissions"]["network"]["allow"] = []

    result = _diff(_variants(tmp_path, make_package(), allow_none, allow_empty))

    assert result["permissions"]["network_allow"] == {"added": [], "removed": []}
    assert result["changed"] is False


@pytest.mark.parametrize(
    "field, value",
    [
        ("description", "A changed description."),
        ("license", "Apache-2.0"),
        ("entry", "README.md"),
        ("homepage", "https://new.example.com"),
        ("repository", "https://new.example.com/repo"),
    ],
)
def test_metadata_fields_are_reported(make_package, tmp_path, field, value):
    def update(manifest, root):
        manifest[field] = value
        if field == "entry":
            (root / "README.md").write_text("# Entry\n", encoding="utf-8")

    result = _diff(_variants(tmp_path, make_package(), mutate_new=update))

    assert result["metadata"] == [{"field": field, "old": {
        "description": "An example skill.", "license": "MIT", "entry": "SKILL.md",
        "homepage": "https://example.com", "repository": "https://example.com/repo",
    }[field], "new": value}]


def test_missing_contract_schemas_are_empty(make_package, tmp_path):
    minimal = make_package({"name": "example-skill", "version": "1.2.3", "description": "An example skill."})
    result = _diff(_variants(tmp_path, minimal))

    assert result["contract"] == {
        "inputs": {
            "added_properties": [], "removed_properties": [], "required_added": [],
            "required_removed": [], "type_changes": [],
        },
        "outputs": {
            "added_properties": [], "removed_properties": [], "required_added": [],
            "required_removed": [], "type_changes": [],
        },
    }
