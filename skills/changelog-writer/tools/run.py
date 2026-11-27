import json, sys

def main():
    data = json.load(sys.stdin)
    groups = [("feat", "Added"), ("fix", "Fixed"), ("docs", "Documentation"), ("other", "Other")]
    buckets = {k: [] for k, _ in groups}
    for c in data.get("commits", []):
        t = c.get("type", "other")
        if t not in buckets:
            t = "other"
        scope = f"**{c['scope']}:** " if c.get("scope") else ""
        buckets[t].append(f"- {scope}{c.get('message', '')}")
    parts = []
    for key, title in groups:
        if buckets[key]:
            parts.append(f"### {title}\n\n" + "\n".join(buckets[key]))
    print(json.dumps({"markdown": "\n\n".join(parts)}))

if __name__ == "__main__":
    main()
