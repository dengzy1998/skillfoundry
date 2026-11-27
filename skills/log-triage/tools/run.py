import json, sys

def main():
    data = json.load(sys.stdin)
    from collections import Counter
    errors = warnings = 0
    counter = Counter()
    for line in data.get("log", "").splitlines():
        if "ERROR" in line:
            errors += 1
            counter[line.strip()] += 1
        elif "WARN" in line:
            warnings += 1
    top = [line for line, _ in counter.most_common(3)]
    print(json.dumps({"errors": errors, "warnings": warnings, "top_errors": top}))

if __name__ == "__main__":
    main()
