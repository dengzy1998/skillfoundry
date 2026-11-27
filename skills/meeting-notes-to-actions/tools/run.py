import json, sys

def main():
    data = json.load(sys.stdin)
    import re
    actions = []
    for line in data.get("notes", "").splitlines():
        s = line.strip(" -\t")
        owner = None
        m = re.search(r"@(\w+)", s)
        if "TODO" in s or m:
            if m:
                owner = m.group(1)
            task = re.sub(r"TODO:?\s*", "", s).strip()
            item = {"task": task}
            if owner:
                item["owner"] = owner
            actions.append(item)
    print(json.dumps({"actions": actions}))

if __name__ == "__main__":
    main()
