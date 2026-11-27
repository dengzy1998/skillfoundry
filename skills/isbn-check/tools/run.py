import json
import re
import sys


def reject_constant(value):
    raise ValueError("invalid JSON constant: " + value)


def run(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    isbn = data.get("isbn")
    if not isinstance(isbn, str):
        raise ValueError("isbn must be a string")
    stripped = re.sub(r"[\s-]", "", isbn)
    normalized = stripped if re.fullmatch(r"[0-9X]*", stripped) else ""
    valid = False
    detected = ""
    if re.fullmatch(r"[0-9]{9}[0-9X]", stripped):
        detected = "ISBN-10"
        values = [10 if character == "X" else int(character) for character in stripped]
        valid = sum(value * (10 - index) for index, value in enumerate(values)) % 11 == 0
    elif re.fullmatch(r"[0-9]{13}", stripped):
        detected = "ISBN-13"
        total = sum(int(character) * (1 if index % 2 == 0 else 3)
                    for index, character in enumerate(stripped))
        valid = stripped.startswith(("978", "979")) and total % 10 == 0
    return {"valid": valid, "format": detected, "normalized": normalized}


def main():
    try:
        output = run(json.load(sys.stdin, parse_constant=reject_constant))
    except (ValueError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(output, allow_nan=False))


if __name__ == "__main__":
    main()
