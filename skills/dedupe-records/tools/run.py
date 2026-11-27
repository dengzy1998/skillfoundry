import json, sys

def main():
    data = json.load(sys.stdin)
    key = data.get("key", "id")
    seen, out = set(), []
    removed = 0
    for r in data.get("records", []):
        k = json.dumps(r.get(key), sort_keys=True)
        if k in seen:
            removed += 1
        else:
            seen.add(k)
            out.append(r)
    print(json.dumps({"records": out, "removed": removed}))

if __name__ == "__main__":
    main()
