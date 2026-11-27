import json, sys

def main():
    data = json.load(sys.stdin)
    fields = data.get("expression", "").split()
    if len(fields) != 5:
        print(json.dumps({"error": "expected 5 fields"}))
        raise SystemExit(2)
    minute, hour, dom, month, dow = fields
    days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    def every(field, unit):
        if field == "*":
            return f"every {unit}"
        if field.startswith("*/"):
            return f"every {field[2:]} {unit}s"
        return f"at {unit} {field}"
    parts = [every(minute, "minute"), every(hour, "hour")]
    if dom != "*":
        parts.append(f"on day {dom} of the month")
    if month != "*":
        parts.append(f"in month {month}")
    if dow != "*":
        names = [days[int(d)] for d in dow.split(",") if d.isdigit() and int(d) < 7]
        parts.append("on " + ", ".join(names) if names else f"on weekday {dow}")
    print(json.dumps({"explanation": "Runs " + ", ".join(parts) + "."}))

if __name__ == "__main__":
    main()
