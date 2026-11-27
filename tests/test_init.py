import pytest

from skillfoundry.cli import main


@pytest.mark.parametrize("template", ["basic", "tool", "research"])
def test_init_templates_validate_lint_and_test(tmp_path, capsys, template):
    root = tmp_path / "Fancy Skill!"

    assert main(["init", str(root), "--template", template]) == 0
    assert main(["validate", str(root)]) == 0
    assert main(["lint", str(root)]) == 0
    assert main(["test", str(root)]) == 0

    output = capsys.readouterr().out
    assert "Initialized" in output
    assert "Valid package: fancy-skill 0.1.0" in output
    assert "PASS" in output
