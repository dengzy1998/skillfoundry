import json, sys
data=json.load(sys.stdin)
text=str(data.get("text", "")).lower()
markers={"en":["the","and","this"],"es":["el","la","que"],"fr":["le","la","et"]}
scores={k:sum(1 for word in words if (" "+word+" ") in (" "+text+" ")) for k,words in markers.items()}
lang=max(scores,key=scores.get) if max(scores.values(), default=0) else "unknown"
confidence=round(scores.get(lang,0)/3, 2) if lang != "unknown" else 0.0
print(json.dumps({"language":lang,"confidence":confidence}))
