import json, sys

def main():
    data = json.load(sys.stdin)
    cues = data.get("cues", [])
    issues = []
    for i, c in enumerate(cues):
        if i > 0 and c.get("start", 0) < cues[i - 1].get("end", 0):
            issues.append({"cue": i, "problem": "overlaps previous cue"})
        if len(c.get("text", "")) > 42:
            issues.append({"cue": i, "problem": "line too long"})
        if c.get("end", 0) <= c.get("start", 0):
            issues.append({"cue": i, "problem": "end not after start"})
    print(json.dumps({"cues": len(cues), "issues": issues}))

if __name__ == "__main__":
    main()
