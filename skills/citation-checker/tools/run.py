import json, sys

def main():
    data = json.load(sys.stdin)
    import re
    issues = []
    doi_re = re.compile(r"^10\.\d{4,}/\S+$")
    for i, c in enumerate(data.get("citations", [])):
        if not c.get("year"):
            issues.append({"index": i, "problem": "missing year"})
        if not c.get("authors"):
            issues.append({"index": i, "problem": "empty authors"})
        doi = c.get("doi")
        if doi is not None and not doi_re.match(str(doi)):
            issues.append({"index": i, "problem": "malformed DOI"})
    print(json.dumps({"checked": len(data.get("citations", [])), "issues": issues}))

if __name__ == "__main__":
    main()
