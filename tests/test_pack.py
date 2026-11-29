import os
import tarfile

import pytest

from skillfoundry.package import load_package
from skillfoundry.pack import pack_package


def test_pack_is_deterministic_and_contains_package_files(make_package, tmp_path):
    root = make_package()
    (root / "tools").mkdir()
    (root / "tools" / "run.py").write_text("#!/usr/bin/env python3\nprint('ok')\n", encoding="utf-8")
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "cached.pyc").write_bytes(b"ignored")
    cache = root / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    cache_canary = "synthetic-test-token-value-0123456789"
    (cache / "nodeids").write_text("API_TOKEN=" + cache_canary, encoding="utf-8")
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("ignored", encoding="utf-8")
    (root / "evidence").mkdir()
    (root / "evidence" / "report.html").write_text("ignored", encoding="utf-8")
    package = load_package(root).package

    first = pack_package(package, tmp_path / "first.tar.gz")
    second = pack_package(package, tmp_path / "second.tar.gz")

    assert first.read_bytes() == second.read_bytes()
    with tarfile.open(first, "r:gz") as archive:
        names = archive.getnames()
        assert names == ["example-skill/SKILL.md", "example-skill/skill.yaml", "example-skill/tools/run.py"]
        assert archive.getmember("example-skill/tools/run.py").mode == 0o755
        assert all("__pycache__" not in name and ".pytest_cache" not in name and ".git" not in name and "/evidence/" not in name for name in names)


@pytest.mark.parametrize("target", ["../../outside", "/tmp/outside", "C:/outside", "..\\outside"])
def test_pack_rejects_escaping_symlinks(make_package, tmp_path, target):
    root = make_package()
    (root / "tools").mkdir()
    (root / "tools" / "link").symlink_to(target)
    with pytest.raises(ValueError, match="unsafe archive symlink"):
        pack_package(root, tmp_path / "unsafe.tar.gz")


def test_pack_rejects_absolute_symlink_even_if_target_is_internal(make_package, tmp_path):
    root = make_package()
    (root / "link").symlink_to(root / "SKILL.md")
    with pytest.raises(ValueError, match="unsafe archive symlink"):
        pack_package(root, tmp_path / "unsafe.tar.gz")


def test_pack_internal_relative_symlink_extracts_inside_target(make_package, tmp_path):
    root = make_package()
    (root / "tools").mkdir()
    (root / "tools" / "instructions").symlink_to("../SKILL.md")
    packed = pack_package(root, tmp_path / "safe.tar.gz")
    destination = tmp_path / "extracted"
    destination.mkdir()
    with tarfile.open(packed) as archive:
        archive.extractall(destination, filter="data")
    link = destination / root.name / "tools" / "instructions"
    assert link.resolve().is_relative_to(destination.resolve())
    assert link.read_text() == (root / "SKILL.md").read_text()


def test_pack_rejects_nonportable_member_name(make_package, tmp_path):
    root = make_package()
    (root / "..\\escape").write_text("unsafe on Windows")
    with pytest.raises(ValueError, match="unsafe archive path"):
        pack_package(root, tmp_path / "unsafe.tar.gz")


def test_pack_ignores_disk_modes_and_timestamps(make_package, tmp_path):
    root = make_package()
    path = root / "SKILL.md"
    first = pack_package(root, tmp_path / "first.tar.gz").read_bytes()
    path.chmod(0o777)
    os.utime(path, (123456789, 123456789))
    second = pack_package(root, tmp_path / "second.tar.gz").read_bytes()
    assert first == second


def test_pack_supports_long_names_and_remains_deterministic(make_package, tmp_path):
    root = make_package()
    long_name = "instruction-" + "x" * 105 + ".md"
    (root / long_name).write_text("long path", encoding="utf-8")

    first = pack_package(root, tmp_path / "first.tar.gz").read_bytes()
    second = pack_package(root, tmp_path / "second.tar.gz").read_bytes()

    assert first == second
    with tarfile.open(tmp_path / "first.tar.gz", "r:gz") as archive:
        assert f"{root.name}/{long_name}" in archive.getnames()
