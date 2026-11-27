import json, sys

def main():
    data = json.load(sys.stdin)
    files = data.get("files", [])
    add = sum(f.get("additions", 0) for f in files)
    dele = sum(f.get("deletions", 0) for f in files)
    biggest = max((f.get("additions", 0) + f.get("deletions", 0) for f in files), default=0)
    if biggest > 300 or dele > 2 * max(add, 1):
        risk = "high"
    elif add + dele > 100:
        risk = "medium"
    else:
        risk = "low"
    summary = f"{len(files)} files changed, +{add}/-{dele}, risk {risk}"
    print(json.dumps({"files_changed": len(files), "additions": add, "deletions": dele, "risk": risk, "summary": summary}))

if __name__ == "__main__":
    main()
