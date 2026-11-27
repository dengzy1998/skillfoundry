import json

import pytest
import yaml

from skillfoundry.catalog import build_catalog
from skillfoundry.cli import main


@pytest.fixture
def catalog_packages(tmp_path):
    packages = tmp_path / "packages"
    for name in ("alpha-skill", "beta-skill"):
        root = packages / name
        (root / "tests").mkdir(parents=True)
        fixture = root / "fixtures" / "sample"
        fixture.mkdir(parents=True)
        (fixture / "tool-output.json").write_text('{"ok": true}', encoding="utf-8")
        (root / "skill.yaml").write_text(yaml.safe_dump({
            "name": name,
            "version": "1.0.0",
            "description": 'A <script>alert("example")</script> & description.',
            "tags": ["<tag>"],
            "runtimes": [{"name": "codex"}],
            "permissions": {"filesystem": {"read": ["<input>"], "write": []}},
            "outputs": {"type": "object", "required": ["ok"]},
        }), encoding="utf-8")
        (root / "SKILL.md").write_text('# Skill\n<script>alert("example")</script> & text', encoding="utf-8")
        (root / "tests" / "conformance.yaml").write_text(yaml.safe_dump([{
            "id": "recorded-<success>", "fixture": "sample", "recorded": True,
            "expect": {"output_matches_schema": True, "output_contains": ["true"]},
        }]), encoding="utf-8")
    (packages / "invalid").mkdir()
    return packages


def test_build_catalog(catalog_packages, tmp_path):
    out = tmp_path / "catalog"
    summary = build_catalog(catalog_packages, out)
    assert summary["built"] == 2
    assert summary["out"] == str(out)
    assert [item["name"] for item in summary["skipped"]] == ["invalid"]
    assert "skill.yaml" in summary["skipped"][0]["errors"][0]
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "SkillFoundry Catalog" in index
    assert "Skipped (invalid)" in index
    assert "<script" not in index.lower()
    assert "&lt;script&gt;" in index
    data = json.loads((out / "catalog.json").read_text(encoding="utf-8"))
    assert data["built"] == 2
    assert data["skipped"] == summary["skipped"]
    assert len(data["skills"]) == 2
    for skill in data["skills"]:
        name = skill["name"]
        assert f'href="{name}.html"' in index
        detail = (out / f"{name}.html").read_text(encoding="utf-8")
        assert "<script" not in detail.lower()
        assert '<pre># Skill\n&lt;script&gt;' in detail
        assert "&lt;input&gt;" in detail
        assert "recorded-&lt;success&gt;" in detail
        assert "PASS" in detail
        assert skill["conformance"]["passed"] == 1
        assert skill["conformance"]["failed"] == 0
        assert skill["lint"]["errors"] == skill["lint"]["warnings"] == 0
        assert skill["runtimes"] == ["codex"]
        assert skill["tags"] == ["<tag>"]


def test_catalog_cli(catalog_packages, tmp_path, capsys):
    out = tmp_path / "catalog"
    assert main(["catalog", "build", str(catalog_packages), "--out", str(out)]) == 0
    assert capsys.readouterr().out == "Catalog: 2 skills, 1 skipped\n"
    assert (out / "index.html").is_file()


@pytest.mark.parametrize("filename", ["alpha-skill.html", "index.html", "catalog.json"])
def test_catalog_cannot_write_through_external_symlink(catalog_packages, tmp_path, filename):
    out = tmp_path / "catalog"
    out.mkdir()
    external = tmp_path / "external"
    external.write_text("keep me")
    (out / filename).symlink_to(external)
    with pytest.raises(ValueError, match="inside"):
        build_catalog(catalog_packages, out)
    assert external.read_text() == "keep me"


def test_catalog_does_not_follow_external_package_directory(catalog_packages, tmp_path):
    external = tmp_path / "external-skill"
    (catalog_packages / "alpha-skill").rename(external)
    (catalog_packages / "alpha-skill").symlink_to(external, target_is_directory=True)
    summary = build_catalog(catalog_packages, tmp_path / "catalog")
    assert summary["built"] == 1
    assert any(item["name"] == "alpha-skill" and "inside" in item["errors"][0] for item in summary["skipped"])
