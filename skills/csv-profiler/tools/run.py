import json, sys

def main():
    data = json.load(sys.stdin)
    import csv, io
    rows = list(csv.reader(io.StringIO(data.get("csv", ""))))
    if not rows:
        print(json.dumps({"rows": 0, "columns": [], "null_counts": {}}))
        raise SystemExit(0)
    header = rows[0]
    body = rows[1:]
    nulls = {h: 0 for h in header}
    for r in body:
        for i, h in enumerate(header):
            if i >= len(r) or r[i].strip() == "":
                nulls[h] += 1
    print(json.dumps({"rows": len(body), "columns": header, "null_counts": nulls}))

if __name__ == "__main__":
    main()
