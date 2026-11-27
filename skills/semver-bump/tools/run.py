import json
import re
import sys


IDENTIFIER = r"(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
PRERELEASE = IDENTIFIER + r"(?:\." + IDENTIFIER + r")*"
VERSION = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-(" + PRERELEASE + r"))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)


def reject_constant(value):
    raise ValueError("invalid JSON constant: " + value)


def run(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    version = data.get("version")
    bump = data.get("bump")
    preid = data.get("preid", "rc")
    if not isinstance(version, str):
        raise ValueError("version must be a string")
    if not isinstance(bump, str) or bump not in ("major", "minor", "patch", "prerelease"):
        raise ValueError("bump must be major, minor, patch or prerelease")
    if not isinstance(preid, str) or re.fullmatch(PRERELEASE, preid) is None:
        raise ValueError("preid must contain valid prerelease identifiers")
    match = VERSION.fullmatch(version)
    if match is None:
        raise ValueError("version must be a valid SemVer 2.0.0 version")
    major, minor, patch = (int(value) for value in match.group(1, 2, 3))
    prerelease = match.group(4)
    suffix = ""
    if bump == "major":
        major, minor, patch = major + 1, 0, 0
    elif bump == "minor":
        minor, patch = minor + 1, 0
    elif bump == "patch":
        patch += 1
    else:
        if prerelease is None:
            patch += 1
        prefix = preid + "."
        number = prerelease[len(prefix):] if prerelease and prerelease.startswith(prefix) else ""
        counter = int(number) + 1 if re.fullmatch(r"[0-9]+", number) else 1
        suffix = "-" + preid + "." + str(counter)
    result = f"{major}.{minor}.{patch}{suffix}"
    return {"previous": version, "version": result, "bump": bump}


def main():
    try:
        data = json.load(sys.stdin, parse_constant=reject_constant)
        output = run(data)
    except (ValueError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(output, allow_nan=False))


if __name__ == "__main__":
    main()
