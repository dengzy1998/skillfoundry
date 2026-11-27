"""Stage 1 command-line interface: validation, inspection, and environment checks."""

from __future__ import annotations

import argparse
import importlib.util
import platform
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from . import __version__
if TYPE_CHECKING:
    from .package import SkillPackage


def _inspect(package: SkillPackage) -> int:
    import yaml

    cases_path = package.root / "tests" / "conformance.yaml"
    count = 0
    if cases_path.exists() or cases_path.is_symlink():
        if not cases_path.resolve().is_relative_to(package.root):
            print("tests/conformance.yaml: must resolve inside the package", file=sys.stderr)
            return 1
        try:
            cases = yaml.safe_load(cases_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            print(f"tests/conformance.yaml: {exc}", file=sys.stderr)
            return 1
        if not isinstance(cases, list):
            print("tests/conformance.yaml: must be a list of cases", file=sys.stderr)
            return 1
        count = len(cases)

    manifest = package.manifest
    permissions = manifest["permissions"]

    def display(value: list[str] | str) -> str:
        return value if isinstance(value, str) else ", ".join(value) or "none"

    print(f"{manifest['name']} {manifest['version']}")
    print(manifest["description"])
    print(f"License: {manifest['license']}")
    print(f"Entry: {manifest['entry']}")
    runtimes = [r["name"] + (f" >= {r['min_version']}" if "min_version" in r else "") for r in manifest["runtimes"]]
    print(f"Runtimes: {display(runtimes)}")
    print(f"Tags: {display(manifest['tags'])}")
    print("Permissions:")
    print(f"  Filesystem read: {display(permissions['filesystem']['read'])}")
    print(f"  Filesystem write: {display(permissions['filesystem']['write'])}")
    print(f"  Network allow: {display(permissions['network']['allow'])}")
    print(f"  Env: {display(permissions['env'])}")
    print(f"  Commands: {display(permissions['commands'])}")
    print(f"Conformance tests: {count}")
    return 0


def _doctor() -> int:
    python_ok = sys.version_info >= (3, 10)
    print(f"Python: {platform.python_version()} ({'OK' if python_ok else 'requires >=3.10'})")
    yaml_ok = importlib.util.find_spec("yaml") is not None
    pytest_ok = importlib.util.find_spec("pytest") is not None
    print(f"PyYAML: {'available' if yaml_ok else 'missing (required)'}")
    print(f"pytest: {'available' if pytest_ok else 'missing (optional; needed for development tests)'}")
    return 0 if python_ok and yaml_ok else 1


def _init_package(directory: Path, template: str) -> int:
    import json

    import yaml

    directory.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", directory.name.lower())).strip("-")
    name = name or "new-skill"
    allowed_hosts = ["api.crossref.org"] if template == "research" else "none"
    commands = ["python3"] if template == "tool" else []
    manifest = {
        "name": name,
        "version": "0.1.0",
        "description": f"A {template} skill package.",
        "license": "MIT",
        "entry": "SKILL.md",
        "permissions": {
            "filesystem": {"read": ["**"], "write": []},
            "network": {"allow": allowed_hosts},
            "env": [],
            "commands": commands,
        },
        "outputs": {
            "type": "object",
            "required": ["ok"],
            "properties": {"ok": {"type": "boolean"}},
        },
    }
    (directory / "skill.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")

    if template == "tool":
        instructions = (
            f"# {name}\n\nRead one JSON object from standard input and pass it to `tools/run.py`. "
            "The helper returns a JSON object with `ok` set to true and echoes the input. "
            "Use only the declared Python command and keep all work within the package.\n"
        )
        (directory / "tools").mkdir(exist_ok=True)
        (directory / "tools" / "run.py").write_text(
            "import json\nimport sys\n\n"
            "payload = json.load(sys.stdin)\n"
            "print(json.dumps({\"ok\": True, \"echo\": payload}))\n",
            encoding="utf-8",
        )
        case = {
            "id": "echo-json",
            "description": "The helper returns a successful result and echoes its JSON input.",
            "run": "tools/run.py",
            "input": {"message": "hello"},
            "expect": {"output_matches_schema": True, "output_contains": ["hello"], "exit_code": 0},
        }
    else:
        if template == "research":
            instructions = (
                f"# {name}\n\nUse this skill to structure a small research task and record its result. "
                "When retrieving bibliographic metadata, use the permitted host api.crossref.org only. "
                "Keep notes concise and return a JSON result with `ok` set to true.\n"
            )
        else:
            instructions = (
                f"# {name}\n\nUse this skill to complete a small task and return a JSON result with `ok` set to true. "
                "Read only the files needed for the task, follow the declared permissions, and keep the result concise.\n"
            )
        case = {
            "id": "recorded-success",
            "description": "A recorded fixture returns a valid successful output.",
            "fixture": "sample",
            "recorded": True,
            "expect": {"output_matches_schema": True},
        }
        fixture_dir = directory / "fixtures" / "sample"
        fixture_dir.mkdir(parents=True, exist_ok=True)
        (fixture_dir / "tool-output.json").write_text(json.dumps({"ok": True}, indent=2) + "\n", encoding="utf-8")
    (directory / "SKILL.md").write_text(instructions, encoding="utf-8")
    tests_dir = directory / "tests"
    tests_dir.mkdir(exist_ok=True)
    (tests_dir / "conformance.yaml").write_text(yaml.safe_dump([case], sort_keys=False), encoding="utf-8")
    print(f"Initialized {template} package: {directory}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run a command and return its exit status (argparse errors exit with 2)."""
    parser = argparse.ArgumentParser(prog="skillfoundry", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("validate", "Validate a skill package"),
        ("inspect", "Summarize a skill package"),
        ("lint", "Lint a skill package"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("pkg", type=Path, help="Path to the package directory")
    test_command = commands.add_parser("test", help="Run package conformance tests")
    test_command.add_argument("pkg", type=Path, help="Path to the package directory")
    test_command.add_argument("--json", action="store_true", help="Print machine-readable results")
    verify_command = commands.add_parser("verify", help="Validate, lint, and test a package")
    verify_command.add_argument("pkg", type=Path, help="Path to the package directory")
    verify_command.add_argument("--out", type=Path, required=True, help="Directory for verification evidence")
    pack_command = commands.add_parser("pack", help="Create a deterministic package archive")
    pack_command.add_argument("pkg", type=Path, help="Path to the package directory")
    pack_command.add_argument("--out", type=Path, required=True, help="Output tar.gz file")
    diff_command = commands.add_parser("diff", help="Compare two skill packages")
    diff_command.add_argument("old", type=Path, help="Path to the older package directory")
    diff_command.add_argument("new", type=Path, help="Path to the newer package directory")
    diff_command.add_argument("--json", action="store_true", help="Print machine-readable results")
    init_command = commands.add_parser("init", help="Scaffold a skill package")
    init_command.add_argument("dir", type=Path, help="Directory to create")
    init_command.add_argument("--template", choices=("basic", "tool", "research"), default="basic")
    catalog_command = commands.add_parser("catalog", help="Build a static skill catalog")
    catalog_commands = catalog_command.add_subparsers(dest="catalog_command", required=True)
    catalog_build = catalog_commands.add_parser("build", help="Build HTML and JSON catalog files")
    catalog_build.add_argument("dir", type=Path, help="Directory containing skill packages")
    catalog_build.add_argument("--out", type=Path, required=True, help="Catalog output directory")
    commands.add_parser("doctor", help="Check Python and dependency availability")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        return _doctor()
    if args.command == "init":
        return _init_package(args.dir, args.template)
    if args.command == "catalog":
        from .catalog import build_catalog

        summary = build_catalog(args.dir, args.out)
        print(f"Catalog: {summary['built']} skills, {len(summary['skipped'])} skipped")
        return 0
    if args.command == "verify":
        from .verify import verify_package

        result = verify_package(args.pkg, args.out)
        print(f"{result['verdict'].upper()}: {result['package']['name']} {result['package']['version']}")
        return 0 if result["verdict"] == "pass" else 1
    if args.command == "diff":
        import json

        from .diff import diff_packages, format_diff
        from .package import load_package

        old_result = load_package(args.old)
        new_result = load_package(args.new)
        valid = True
        for result in (old_result, new_result):
            if not result.valid:
                valid = False
                for error in result.errors:
                    print(f"error: {error}", file=sys.stderr)
        if not valid:
            return 1
        assert old_result.package is not None
        assert new_result.package is not None
        diff = diff_packages(old_result.package, new_result.package)
        if args.json:
            print(json.dumps(diff, indent=2, sort_keys=True))
        else:
            print(format_diff(diff), end="")
        return 1 if diff["changed"] else 0
    from .package import load_package

    result = load_package(args.pkg)
    if not result.valid:
        for error in result.errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    assert result.package is not None
    if args.command == "pack":
        from .pack import pack_package

        packed = pack_package(result.package, args.out)
        print(f"Packed {result.package.manifest['name']} to {packed}")
        return 0
    if args.command == "inspect":
        return _inspect(result.package)
    if args.command == "lint":
        from .lint import lint_package

        findings = lint_package(result.package)
        for finding in findings:
            location = f":{finding['line']}" if "line" in finding else ""
            print(f"{finding['severity'].upper()} {finding['rule']}{location}: {finding['message']}")
        return 1 if any(item["severity"] == "error" for item in findings) else 0
    if args.command == "test":
        import json

        from .runner import run_conformance

        result_data = run_conformance(result.package)
        if args.json:
            print(json.dumps(result_data, sort_keys=True))
        else:
            for case in result_data["cases"]:
                status = "PASS" if case["passed"] else "FAIL"
                print(f"{status} {case['id']}")
                for failure in case["failures"]:
                    print(f"  {failure}")
        return 1 if result_data["failed"] else 0
    print(f"Valid package: {result.package.manifest['name']} {result.package.manifest['version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
