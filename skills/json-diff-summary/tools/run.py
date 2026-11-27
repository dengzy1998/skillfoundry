import json
import sys


def reject_constant(value):
    raise ValueError("invalid JSON constant: " + value)


def kind(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def run(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    if "before" not in data or "after" not in data:
        raise ValueError("before and after are required")
    added = []
    removed = []
    changed = []

    def compare(before, after, path):
        before_kind = kind(before)
        if before_kind != kind(after):
            changed.append({"path": path, "old": before, "new": after})
        elif before_kind == "object":
            for key in sorted(before.keys() | after.keys()):
                child = path + "." + key
                if key not in before:
                    added.append(child)
                elif key not in after:
                    removed.append(child)
                else:
                    compare(before[key], after[key], child)
        elif before_kind == "array":
            shared = min(len(before), len(after))
            for index in range(shared):
                compare(before[index], after[index], f"{path}[{index}]")
            added.extend(f"{path}[{index}]" for index in range(shared, len(after)))
            removed.extend(f"{path}[{index}]" for index in range(shared, len(before)))
        elif before != after:
            changed.append({"path": path, "old": before, "new": after})

    compare(data["before"], data["after"], "$")
    added.sort()
    removed.sort()
    changed.sort(key=lambda item: item["path"])
    return {
        "added": added,
        "removed": removed,
        "changed": changed,
        "summary": {"added": len(added), "removed": len(removed), "changed": len(changed)},
    }


def main():
    try:
        output = run(json.load(sys.stdin, parse_constant=reject_constant))
        rendered = json.dumps(output, allow_nan=False)
    except (ValueError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(rendered)


if __name__ == "__main__":
    main()
