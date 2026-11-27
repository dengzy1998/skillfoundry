import json
import sys
import unicodedata


def reject_constant(value):
    raise ValueError("invalid JSON constant: " + value)


def run(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    text = data.get("text")
    separator = data.get("separator", "-")
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if not isinstance(separator, str) or separator not in ("-", "_"):
        raise ValueError("separator must be - or _")
    if "max_length" in data:
        limit = data["max_length"]
        if type(limit) is not int or limit < 1:
            raise ValueError("max_length must be a positive integer")
    else:
        limit = None
    normalized = unicodedata.normalize("NFKD", text.lower())
    characters = []
    for character in normalized:
        if unicodedata.combining(character):
            continue
        if character.isalnum():
            characters.append(character)
        elif characters and characters[-1] != separator:
            characters.append(separator)
    slug = "".join(characters).strip(separator)
    if limit is not None and len(slug) > limit:
        prefix = slug[:limit]
        if slug[limit] != separator and separator in prefix:
            prefix = prefix.rsplit(separator, 1)[0]
        slug = prefix.rstrip(separator)
    return {"slug": slug}


def main():
    try:
        output = run(json.load(sys.stdin, parse_constant=reject_constant))
    except (ValueError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(output, allow_nan=False))


if __name__ == "__main__":
    main()
