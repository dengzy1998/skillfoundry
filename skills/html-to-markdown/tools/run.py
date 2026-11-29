import json, re, sys
data = json.load(sys.stdin)
value = str(data.get("html", ""))
value = re.sub(r"<h([1-6])>(.*?)</h\1>", lambda m: "#" * int(m.group(1)) + " " + m.group(2).strip() + "\n", value, flags=re.I|re.S)
value = re.sub(r"<a\s+href=[\"']([^\"']+)[\"']>(.*?)</a>", r"[\2](\1)", value, flags=re.I|re.S)
value = re.sub(r"</?p>", "\n", value, flags=re.I)
value = re.sub(r"<[^>]+>", "", value)
print(json.dumps({"markdown": re.sub(r"\n{3,}", "\n\n", value).strip()}))
