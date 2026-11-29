import json, re, sys
data = json.load(sys.stdin)
title = str(data.get("title", ""))
branch = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
print(json.dumps({"branch": branch[: fifty] if (fifty := 50) else branch}))
