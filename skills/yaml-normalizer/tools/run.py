import json, sys, yaml
data=yaml.safe_load(sys.stdin)
if not isinstance(data, dict): raise SystemExit("expected mapping")
print(json.dumps({"normalized": json.dumps(data, sort_keys=True, separators=(",", ":"))}))
