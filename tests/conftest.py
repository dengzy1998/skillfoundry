from copy import deepcopy

import pytest
import yaml


@pytest.fixture
def manifest():
    return {
        "name": "example-skill",
        "version": "1.2.3",
        "description": "An example skill.",
        "license": "MIT",
        "authors": ["Example Author"],
        "homepage": "https://example.com",
        "repository": "https://example.com/repo",
        "runtimes": [{"name": "codex", "min_version": "1.0"}],
        "permissions": {
            "filesystem": {"read": ["fixtures/**"], "write": ["output/**"]},
            "network": {"allow": ["example.com"]},
            "env": ["EXAMPLE_MODE"],
            "commands": ["python3"],
        },
        "inputs": {"type": "object", "properties": {"text": {"type": "string"}}},
        "outputs": {"type": "object"},
        "tags": ["coding"],
        "entry": "SKILL.md",
    }


@pytest.fixture
def make_package(tmp_path, manifest):
    def make(data=None, entry=True):
        root = tmp_path / "example-skill"
        root.mkdir(exist_ok=True)
        value = deepcopy(manifest if data is None else data)
        (root / "skill.yaml").write_text(yaml.safe_dump(value), encoding="utf-8")
        if entry:
            destination = root / value.get("entry", "SKILL.md")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text("# Example\nFollow the declared contract.\n", encoding="utf-8")
        return root
    return make
