import json, sys

def main():
    data = json.load(sys.stdin)
    words = data.get("text", "").split()
    chunks, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if len(trial) > 262 and cur:
            chunks.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        chunks.append(cur)
    n = len(chunks)
    posts = [f"{c} ({i + 1}/{n})" for i, c in enumerate(chunks)]
    print(json.dumps({"posts": posts, "count": n}))

if __name__ == "__main__":
    main()
