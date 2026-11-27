import json, sys

def main():
    data = json.load(sys.stdin)
    text = data.get("text", "")
    words = len(text.split()) if text.strip() else 0
    lines = text.count("\n") + 1 if text else 0
    print(json.dumps({"words": words, "lines": lines, "characters": len(text)}))

if __name__ == "__main__":
    main()
