import json
import re
import sys


FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*)|$)")


def reject_constant(value):
    raise ValueError("invalid JSON constant: " + value)


def run(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    markdown = data.get("markdown")
    depth = data.get("max_depth", 3)
    if not isinstance(markdown, str):
        raise ValueError("markdown must be a string")
    if type(depth) is not int or not 1 <= depth <= 6:
        raise ValueError("max_depth must be an integer from 1 through 6")
    headings = []
    used = set()
    fence_character = None
    fence_length = 0
    for line in markdown.splitlines():
        fence = FENCE.fullmatch(line)
        if fence_character is not None:
            if (fence is not None and fence.group(1)[0] == fence_character
                    and len(fence.group(1)) >= fence_length and not fence.group(2).strip()):
                fence_character = None
            continue
        if fence is not None:
            marker, info = fence.groups()
            if marker[0] == "~" or "`" not in info:
                fence_character, fence_length = marker[0], len(marker)
                continue
        match = HEADING.fullmatch(line)
        if match is None:
            continue
        level = len(match.group(1))
        title = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", match.group(2) or "").strip()
        base = re.sub(r"[^\w\s-]", "", title.lower())
        base = re.sub(r"\s", "-", base)
        anchor = base
        suffix = 0
        while anchor in used:
            suffix += 1
            anchor = base + "-" + str(suffix)
        used.add(anchor)
        if level <= depth:
            headings.append({"level": level, "title": title, "anchor": anchor})
    shallowest = min((heading["level"] for heading in headings), default=1)
    toc = "\n".join(
        "  " * (heading["level"] - shallowest)
        + f"- [{heading['title']}](#{heading['anchor']})"
        for heading in headings
    )
    return {"toc": toc, "headings": headings}


def main():
    try:
        output = run(json.load(sys.stdin, parse_constant=reject_constant))
    except (ValueError, TypeError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(output, allow_nan=False))


if __name__ == "__main__":
    main()
