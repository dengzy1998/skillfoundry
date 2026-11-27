import pytest

from skillfoundry.package import load_package


def test_load_package(make_package):
    root = make_package()
    result = load_package(str(root))
    assert result.valid
    assert result.errors == []
    assert result.package.root == root.resolve()
    assert result.package.entry == root / "SKILL.md"


def test_relative_package(make_package, monkeypatch):
    root = make_package()
    monkeypatch.chdir(root.parent)
    assert load_package(root.name).valid


def test_custom_entry(make_package, manifest):
    manifest["entry"] = "instructions/start.md"
    root = make_package(manifest)
    result = load_package(root)
    assert result.valid
    assert result.package.entry.read_text().startswith("# Example")


def test_missing_package(tmp_path):
    result = load_package(tmp_path / "missing")
    assert not result.valid
    assert result.package is None
    assert result.errors[0].code == "structure"


def test_file_not_package(tmp_path):
    path = tmp_path / "file"
    path.touch()
    assert not load_package(path).valid


def test_missing_manifest(tmp_path):
    (tmp_path / "SKILL.md").write_text("# Skill\n", encoding="utf-8")
    result = load_package(tmp_path)
    assert not result.valid
    assert result.package is None
    assert result.errors[0].code == "io"
    assert result.errors[0].path == str(tmp_path / "skill.yaml")


def test_invalid_manifest(make_package, manifest):
    manifest["version"] = "oops"
    result = load_package(make_package(manifest))
    assert not result.valid
    assert result.package is None
    assert result.errors[0].path == "version"


def test_missing_entry(make_package):
    result = load_package(make_package(entry=False))
    assert not result.valid
    assert result.package is None
    assert result.errors[0].path == "entry"
    assert result.errors[0].code == "structure"


def test_entry_is_directory(make_package):
    root = make_package(entry=False)
    (root / "SKILL.md").mkdir()
    assert not load_package(root).valid


@pytest.mark.parametrize("directory", ["tools", "fixtures", "tests", "examples"])
def test_optional_directories(make_package, directory):
    root = make_package()
    (root / directory).mkdir()
    assert load_package(root).valid


@pytest.mark.parametrize("directory", ["tools", "fixtures", "tests", "examples"])
def test_optional_directory_is_file(make_package, directory):
    root = make_package()
    (root / directory).touch()
    result = load_package(root)
    assert not result.valid
    assert result.errors[0].path == directory


def test_entry_symlink_escape(make_package, tmp_path):
    root = make_package(entry=False)
    external = tmp_path / "external.md"
    external.write_text("outside")
    (root / "SKILL.md").symlink_to(external)
    result = load_package(root)
    assert not result.valid
    assert "inside" in result.errors[0].message


def test_entry_internal_symlink(make_package):
    root = make_package(entry=False)
    (root / "instructions.md").write_text("instructions")
    (root / "SKILL.md").symlink_to("instructions.md")
    assert load_package(root).valid


@pytest.mark.parametrize("directory", ["tools", "fixtures", "tests", "examples"])
def test_directory_symlink_escape(make_package, tmp_path, directory):
    root = make_package()
    (root / directory).symlink_to(tmp_path, target_is_directory=True)
    assert not load_package(root).valid


def test_multiple_structural_errors(make_package):
    root = make_package(entry=False)
    (root / "tools").touch()
    (root / "fixtures").touch()
    assert {e.path for e in load_package(root).errors} == {"entry", "tools", "fixtures"}


def test_manifest_symlink_escape(make_package, tmp_path):
    root = make_package()
    external = tmp_path / "external.yaml"
    (root / "skill.yaml").rename(external)
    (root / "skill.yaml").symlink_to(external)
    result = load_package(root)
    assert not result.valid
    assert result.errors[0].path == "skill.yaml"
    assert "inside" in result.errors[0].message


def test_custom_entry_does_not_allow_external_skill_md(make_package, manifest, tmp_path):
    manifest["entry"] = "instructions.md"
    root = make_package(manifest)
    external = tmp_path / "external.md"
    external.write_text("outside")
    (root / "SKILL.md").symlink_to(external)
    result = load_package(root)
    assert not result.valid
    assert result.errors[0].path == "SKILL.md"
