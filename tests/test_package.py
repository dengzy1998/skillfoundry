import pytest
from pathlib import Path

from skillfoundry.lint import lint_package
from skillfoundry.package import load_package
from skillfoundry.runner import run_conformance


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


def test_empty_instruction_entry_is_a_blocking_error(make_package):
    root = make_package()
    (root / "SKILL.md").write_text("  \n", encoding="utf-8")
    result = load_package(root)
    assert not result.valid
    assert any(error.code == "instructions" and "empty" in error.message for error in result.errors)


def test_instruction_entry_must_be_utf8(make_package):
    root = make_package()
    (root / "SKILL.md").write_bytes(b"# Skill\n\xff")
    result = load_package(root)
    assert not result.valid
    assert any(error.code == "instructions" and "UTF-8" in error.message for error in result.errors)


@pytest.mark.parametrize("text", ["Follow the requested task.\n", "# Example\n<!-- template only -->\n"])
def test_incomplete_instruction_structure_is_an_advisory(make_package, text):
    root = make_package()
    (root / "SKILL.md").write_text(text, encoding="utf-8")
    result = load_package(root)
    assert result.valid
    assert result.warnings
    assert all(error.code.startswith("instruction-") for error in result.warnings)


def test_complete_short_instruction_has_no_advisory(make_package):
    root = make_package()
    (root / "SKILL.md").write_text("# Example\n\nFollow the declared contract.\n", encoding="utf-8")
    result = load_package(root)
    assert result.valid
    assert result.warnings == []


def test_nested_symlink_escape_is_rejected(make_package, tmp_path):
    root = make_package()
    (root / "tools").mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("print('outside')")
    (root / "tools" / "run.py").symlink_to(outside)
    result = load_package(root)
    assert not result.valid
    assert any(error.path == "tools/run.py" and error.code == "symlink" for error in result.errors)


def test_internal_directory_symlink_is_rejected(make_package):
    root = make_package()
    (root / "fixtures").mkdir()
    (root / "tools").symlink_to("fixtures", target_is_directory=True)
    result = load_package(root)
    assert not result.valid
    assert any(error.path == "tools" and "directory symlinks" in error.message for error in result.errors)


def test_internal_file_symlink_is_supported(make_package):
    root = make_package()
    (root / "tools").mkdir()
    (root / "tools" / "instructions.md").symlink_to("../SKILL.md")
    result = load_package(root)
    assert result.valid


@pytest.mark.parametrize("names", [("guide.md", "Guide.md"), ("é.md", "e\u0301.md")])
def test_case_or_unicode_colliding_paths_are_rejected(make_package, names):
    root = make_package()
    (root / names[0]).write_text("one", encoding="utf-8")
    (root / names[1]).write_text("two", encoding="utf-8")
    result = load_package(root)
    assert not result.valid
    assert any("collides" in error.message for error in result.errors)


def test_windows_style_filename_is_rejected_as_nonportable(make_package):
    root = make_package()
    (root / "..\\escape.txt").write_text("unsafe on Windows", encoding="utf-8")
    result = load_package(root)
    assert not result.valid
    assert any(error.code == "path" and "not portable" in error.message for error in result.errors)


@pytest.mark.skipif(not hasattr(__import__("os"), "mkfifo"), reason="FIFO creation is unavailable")
def test_special_file_is_rejected(make_package):
    import os

    root = make_package()
    os.mkfifo(root / "pipe")
    result = load_package(root)
    assert not result.valid
    assert any(error.path == "pipe" and "special files" in error.message for error in result.errors)


def test_symlink_loop_is_reported_without_traceback(make_package):
    root = make_package()
    (root / "loop").symlink_to("loop")
    result = load_package(root)
    assert not result.valid
    assert any(error.path == "loop" and error.code == "symlink" for error in result.errors)


def test_skillpay_ready_example_is_a_current_standard_package():
    root = Path(__file__).resolve().parents[1] / "examples" / "skillpay-ready-package"
    result = load_package(root)
    assert result.valid
    assert result.package.manifest["name"] == "agenda-builder"
    assert lint_package(result.package) == []
    assert run_conformance(result.package)["failed"] == 0
