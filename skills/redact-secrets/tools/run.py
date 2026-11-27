import json
import re
import sys


PATTERNS = [
    ("bearer", re.compile(r"\bBearer\s+\S{8,}"), "Bearer [REDACTED]"),
    ("email", re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\b"), "[REDACTED]"),
    ("hex-token", re.compile(r"(?<![A-Za-z0-9_])[0-9A-Fa-f]{32,}(?![A-Za-z0-9_])"), "[REDACTED]"),
    ("long-number", re.compile(r"(?<!\d)\d(?:[ -]?\d){11,}(?!\d)"), "[REDACTED]"),
]


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or "text" not in data or not isinstance(data["text"], str):
            raise ValueError("text must be a string")
        redacted = data["text"]
        findings = []
        for kind, pattern, replacement in PATTERNS:
            redacted, count = pattern.subn(replacement, redacted)
            if count:
                findings.append({"kind": kind, "count": count})
        print(json.dumps({"redacted": redacted, "findings": findings, "total": sum(item["count"] for item in findings)}))
    except (json.JSONDecodeError, ValueError, TypeError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
