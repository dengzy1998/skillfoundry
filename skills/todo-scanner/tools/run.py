import json
import re
import sys


def reject_constant(value):
    raise ValueError("invalid JSON constant: " + value)


def run(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    text = data.get("text")
    markers = data.get("markers", ["TODO", "FIXME", "HACK", "XXX"])
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if not isinstance(markers, list) or any(not isinstance(marker, str) for marker in markers):
        raise ValueError("markers must be an array of strings")
    nonempty = [marker for marker in markers if marker]
    if not nonempty:
        return {"count": 0, "items": []}
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(marker) for marker in nonempty) + r")\b")
    items = []
    for number, line in enumerate(text.splitlines(), 1):
        match = pattern.search(line)
        if match is None:
            continue
        remainder = line[match.end():].strip()
        if remainder.startswith(":"):
            remainder = remainder[1:].strip()
        items.append({"line": number, "marker": match.group(), "text": remainder})
    return {"count": len(items), "items": items}


def main():
    try:
        output = run(json.load(sys.stdin, parse_constant=reject_constant))
    except (ValueError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(output, allow_nan=False))


if __name__ == "__main__":
    main()
