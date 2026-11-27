import json
import re
import sys


def luminance(color):
    if not isinstance(color, str) or not re.fullmatch(r"#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", color):
        raise ValueError("colors must contain three or six hex digits with an optional leading hash")
    color = color.removeprefix("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    channels = [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict) or "foreground" not in data or "background" not in data:
            raise ValueError("foreground and background are required")
        first, second = luminance(data["foreground"]), luminance(data["background"])
        ratio = (max(first, second) + 0.05) / (min(first, second) + 0.05)
        result = {"ratio": round(ratio, 2), "aa_normal": ratio >= 4.5, "aa_large": ratio >= 3.0,
                  "aaa_normal": ratio >= 7.0, "aaa_large": ratio >= 4.5}
    except (ValueError, TypeError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
